"""DV-5474(AR-63 P1): 롤플레이 레포 `~/workspace/roleplay` — DV가 고치는 파일 옮기기·단위 시험·운영 엔진 실측.

DV가 고치는 파일의 원본은 DV 홈 `work/roleplay-src/`다. `sync`는 그 목록(MANAGED)만 레포로 옮겨 커밋한다 — `plays/`는 건드리지 않는다.

  rp test [트리=work/roleplay-src]       — tools/test_rp.py 단위 시험. 0 통과 · 1 실패
  rp sync <ID>                           — 원본 → 레포(없으면 git init·git config ikran.grokModel grok-4.7·ikran.grokMemory false),
                                           tools/rp 실행 권한, .claude/skills/rp-play symlink, 레포에서 단위 시험, 바뀐 것만 커밋. 0 됨 · 1 실패
  rp diff [--full]                       — DV-5992: 원본 ↔ 레포 MANAGED 파일 견주기(+최근 커밋·status). 0 같음 · 1 다름
  rp pull [파일…]                         — DV-5992: 레포에서 바뀐 MANAGED 파일(안 주면 전부)을 원본으로 가져옴. 그 뒤 sync
  ** 실행 안에서 ~/workspace/roleplay를 cp·git -C·ls·rm으로 직접 건드리지 않는다 — 이 하위 명령으로만(DV-5992) **
  rp live <ID> <시나리오.json>           — 운영 엔진으로 레포 세션을 시나리오대로 돌려 턴마다 시간·비용·글자 수·도구 호출·rp turn 호출 수·
                                           실제 model·effort를 work/rp-<ID>/<label>.json에 쌓는다(턴마다 저장). 끝나면(실패해도) 시험 세션을 닫고
                                           엔진 DB에서 지우고, plays/<세션>/를 지우고, 시험이 남긴 커밋만 되돌린다. 0 모두 돎 · 1 실패
  rp live <ID> <시나리오.json> --sync    — 다른 rp live가 끝나길(2시간까지) 기다려 sync한 뒤 live(DV-5508)
  rp replay <ID> <세션> [N=30]           — DV-14645: 레포 세션 로그 앞 N턴을 임시 RP_ROOT에 복사해 턴마다 원본 판 `rp digest`를
                                           실제 빠른 모델로 불러 돈·시간·기억 수를 잰다(레포는 읽기만). 0 됨 · 1 실패가 1/5 넘음
  rp slip-replay <ID> <fixture.json>     — DV-14733: 지어낸 롤플레이로 설정 검수 재생 시험(심은 어긋남을 다음 지시가 짚나). 0 4/5 이상 · 1 아님
  rp fresh                               — DV-14733: 레포 세션별 '새 소재 비율' 분포(정체 기준 맞추기, 숫자만)
  rp long <N>                        — DV-14694: 디렉터 정리(digest.jsonl) 턴이 N개 이상인 실제 세션이 있나(읽기만, 숫자만, waits용). 0 있음 · 1 아직
  rp world <ID> <시나리오.json>          — DV-14883: 세션 1개 12턴 중 턴 6 세이브·디렉터 패널 바꾸기·노바식 글 고침·불러오기(+after_load 1턴)·
                                           턴 4 갈라 내기·세이브 지우기/되돌리기를 운영 엔진으로. 원본 파일 해시·대화 줄 수를 전후로 견줘
                                           work/rp-<ID>/world-check.json에. 정리는 rp live와 같다(만든 세션 셋 모두). 0 됨 · 1 실패
  rp report <ID>                      — work/rp-<ID>/*.json을 표로(되풀이·씬 반영·금지 낱말·말투 지표, 말투 표: 도구 앞 글·카드·소재 금지·대명사)
  rp nova-try <ID>                       — DV-5494: 다른 rp 실측이 끝나길 기다린 뒤 롤플레이 세션 1턴 → 노바(rp:<세션>) 말투 바꾸기 →
                                           묻나·"1" 뒤 write_file·plays 커밋 → 다음 턴 반영. 끝나면 두 세션·plays·시험 커밋 지움. 0 모두 됨 · 1 아님

시나리오: {"sessions":[{"label","backend","model"?,"effort"?,"turns":[{"text","scene"?:{"name","text"},"expect"?:[낱말],"forbid"?:[낱말],
          "edit"?:<앞 턴 번호 — 그 내 말을 [✎ 수정]으로 고쳐 보냄, DV-5937>,"ooc"?:<OOC 지시, DV-14697>}],"forbid"?:[낱말]}]}
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter

REPO = os.path.expanduser("~/workspace/roleplay")
MANAGED = ["AGENTS.md", "CLAUDE.md", "README.md", ".gitignore", "tools/rp", "tools/rp.py", "tools/test_rp.py",
           "deck/beats.md", "deck/moods.md", "deck/events.md", "templates/play.md", ".grok/skills/rp-play/SKILL.md"]
GIT_ID = ["-c", "user.name=moonlet-dv", "-c", "user.email=dv@localhost", "-c", "core.quotePath=false"]  # 한글 파일 이름을 따옴표 없이


def g(*args, cwd=None, check=False):
    r = subprocess.run(["git", "-C", cwd or REPO, *GIT_ID, *args], capture_output=True, text=True)  # REPO는 부를 때 읽는다(--repo, DV-5928)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(args)} 실패: {r.stderr.strip()}")
    return r


def unit(tree):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("MOONLET_CC_SESSION", None)
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tools", "-p", "test_*.py", "-v"],
                       cwd=tree, capture_output=True, text=True, env=env, timeout=300)
    print(r.stderr.strip()[-3000:])
    return r.returncode


def sync(dv, tid):
    if _others_live():  # 도는 실측이 지침을 중간에 바꿔 읽으면 그 측정이 섞인다(DV-5508)
        print("[rp live가 도는 중 — 끝난 뒤 다시]", _others_live())
        return 1
    src = f"{dv.WORK}/roleplay-src"
    fresh = not os.path.isdir(f"{REPO}/.git")
    if fresh:
        os.makedirs(REPO, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", "main", REPO], check=True)
        print(f"새 레포 {REPO}")
    for k, v in (("ikran.grokModel", "grok-4.7"), ("ikran.grokMemory", "false"), ("ikran.nova", "rp")):  # nova: DV-5494
        g("config", k, v, check=True)
    for rel in MANAGED:
        dst = f"{REPO}/{rel}"
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(f"{src}/{rel}", dst)
    os.chmod(f"{REPO}/tools/rp", 0o755)
    link = f"{REPO}/.claude/skills/rp-play"
    os.makedirs(os.path.dirname(link), exist_ok=True)
    if not os.path.islink(link):
        os.symlink("../../.grok/skills/rp-play", link)
    os.makedirs(f"{REPO}/plays", exist_ok=True)
    if not os.path.exists(f"{REPO}/plays/.gitkeep"):
        open(f"{REPO}/plays/.gitkeep", "w").close()
    shutil.rmtree(f"{REPO}/tools/__pycache__", ignore_errors=True)
    rc = unit(REPO)
    if rc:
        print("[레포 단위 시험 실패 — 커밋 안 함]")
        return 1
    paths = MANAGED + [".claude/skills/rp-play", "plays/.gitkeep"]
    g("add", "--", *paths, check=True)
    if g("diff", "--cached", "--quiet", "--", *paths).returncode == 0:
        print("바뀐 것 없음(커밋 안 함)")
    else:
        g("commit", "-q", "-m", f"{'처음 만듦' if fresh else '도구·덱·지침 갱신'} ({tid})", "--", *paths, check=True)
    print(g("log", "--oneline", "-3").stdout.strip())
    print("git config:", g("config", "--get-regexp", "^ikran").stdout.strip().replace("\n", " · "))
    print("status:", g("status", "--short").stdout.strip() or "깨끗")
    return 0


def diff(dv, full):
    """DV-5992: 원본(work/roleplay-src) ↔ 레포를 MANAGED 파일끼리 견주고 레포의 최근 커밋·상태를 보인다."""
    import difflib
    src, n = f"{dv.WORK}/roleplay-src", 0
    for rel in MANAGED:
        a, b = f"{src}/{rel}", f"{REPO}/{rel}"
        ta = open(a, encoding="utf-8").read().splitlines() if os.path.exists(a) else None
        tb = open(b, encoding="utf-8").read().splitlines() if os.path.exists(b) else None
        if ta == tb:
            continue
        n += 1
        if ta is None or tb is None:
            print(f"{rel}: {'원본' if ta is None else '레포'}에 없음")
            continue
        d = list(difflib.unified_diff(ta, tb, f"src/{rel}", f"repo/{rel}", lineterm="", n=1))
        plus = sum(1 for x in d if x.startswith("+") and not x.startswith("+++"))
        minus = sum(1 for x in d if x.startswith("-") and not x.startswith("---"))
        print(f"{rel}: 레포 쪽 +{plus} -{minus}")
        if full:
            print("\n".join(d[:400]))
    print(f"다른 파일 {n}개 / {len(MANAGED)}")
    print(g("log", "--oneline", "-5").stdout.strip())
    print("status:", g("status", "--short").stdout.strip() or "깨끗")
    return 1 if n else 0


def pull(dv, rels):
    """DV-5992: 레포에서 바뀐 MANAGED 파일을 원본으로 가져온다(레포를 직접 고친 뒤 원본을 맞출 때). 그 뒤 sync로 다시 반영."""
    bad = [r for r in rels if r not in MANAGED]
    if bad:
        print("[MANAGED 목록에 없는 파일]", bad)
        return 2
    for rel in rels or MANAGED:
        a, b = f"{dv.WORK}/roleplay-src/{rel}", f"{REPO}/{rel}"
        if os.path.exists(b) and (not os.path.exists(a) or open(a, "rb").read() != open(b, "rb").read()):
            os.makedirs(os.path.dirname(a), exist_ok=True)
            shutil.copyfile(b, a)
            print("가져옴:", rel)
    return 0


# ── 실측 ──
def _events_after(dv, sid, after):
    _, evs = dv._cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
    return [e for e in (evs if isinstance(evs, list) else []) if e["seq"] > after]


def _last_seq(dv, sid):
    _, evs = dv._cc_req("GET", f"/v1/sessions/{sid}/events?limit=1")
    return evs[-1]["seq"] if isinstance(evs, list) and evs else 0


def _read_jsonl(path):
    try:
        return [json.loads(x) for x in open(path).read().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def run_session(dv, spec, out_dir, made):
    label, backend = spec["label"], spec["backend"]
    rec = {"label": label, "backend": backend, "turns": [], "session": None}
    path = f"{out_dir}/{label}.json"
    rid = spec["_repo_id"]
    try:
        _turns(dv, spec, rec, path, rid, made, label, backend)
    finally:  # 실패해도 지우기 전에 디렉터 기록을 남긴다(DV-5491: 턴 10에서 끊겨 directives가 사라짐)
        sid = rec["session"]
        lock = f"{REPO}/plays/{sid}/log/digest.lock"
        if sid and os.path.exists(lock):  # DV-14645: 뒤에서 도는 정리가 끝나길(최대 200초) 기다려 그 줄까지 남긴다
            import fcntl
            with open(lock) as lf:
                for _ in range(200):
                    try:
                        fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                        break
                    except OSError:
                        time.sleep(1)
        for name in ("directives.jsonl", "turns.jsonl", "calls.jsonl", "digest.jsonl", "digest-errors.jsonl", "digest.out"):
            p = f"{REPO}/plays/{sid}/log/{name}"
            if sid and os.path.exists(p):
                shutil.copyfile(p, f"{out_dir}/{label}-{name}")
    return rec


def _turns(dv, spec, rec, path, rid, made, label, backend):
    sid, after = spec.get("_sid"), 0  # DV-14883: _sid가 있으면 그 세션에 이어 보낸다(만든 세션이 아니니 made에 안 넣는다)
    rec["session"] = sid
    for i, t in enumerate(spec["turns"], 1):
        if t.get("scene") and sid:
            sc = t["scene"]
            r = subprocess.run([sys.executable, f"{REPO}/tools/rp.py", "--session", str(sid), "scene", sc["name"], "--text", sc["text"]],
                               capture_output=True, text=True, cwd=REPO)
            print(f"[{label}] 턴 {i} 앞 씬 바꿈: {r.stdout.strip() or r.stderr.strip()}")
        since, t0 = time.time() - 1, time.time()
        if sid is None:
            body = {"repo_id": rid, "backend": backend, "text": t["text"]}
            body.update({k: spec[k] for k in ("model", "effort") if spec.get(k)})
            code, s = dv._cc_req("POST", "/v1/sessions", body)
            if code != 200:
                raise RuntimeError(f"[{label}] 세션 시작 실패 {code} {s}")
            sid = s["session"]["id"]
            made.append(sid)
            rec["session"] = sid
        elif t.get("regen"):  # DV-14645: 마지막 답 [다시 받기](LEADER-641) — grok이 새 대화로 떠 앞 맥락을 잃는다
            after = _last_seq(dv, sid)
            code, s = dv._cc_req("POST", f"/v1/sessions/{sid}/regenerate", {})
            if code != 200:
                raise RuntimeError(f"[{label}] 턴 {i} 다시 받기 실패 {code} {s}")
        elif t.get("edit"):  # DV-5937: 앞 턴 n의 내 말을 [✎ 수정]으로 고쳐 보냄(LEADER-1228)
            after = _last_seq(dv, sid)
            seq = rec["turns"][t["edit"] - 1]["user_seq"]
            code, s = dv._cc_req("POST", f"/v1/sessions/{sid}/edit", {"seq": seq, "text": t["text"]})
            if code != 200:
                raise RuntimeError(f"[{label}] 턴 {i} 수정 실패 {code} {s}")
        else:
            after = _last_seq(dv, sid)
            body = {"text": t["text"], **({"ooc": t["ooc"]} if t.get("ooc") else {})}  # DV-14697: OOC 칩으로 보낸 진행 지시(UX-371)
            code, s = dv._cc_req("POST", f"/v1/sessions/{sid}/messages", body)
            if code != 200:
                raise RuntimeError(f"[{label}] 턴 {i} 보내기 실패 {code} {s}")
        info = dv._cc_wait_idle(sid, 900)
        wall = round(time.time() - t0, 1)
        time.sleep(2)
        evs = _events_after(dv, sid, after)
        end = next((e["data"] for e in reversed(evs) if e["kind"] == "turn_end"), {})
        user_seq = next((e["seq"] for e in evs if e["kind"] == "user"), None)
        answer = "\n\n".join(e["data"].get("text") or "" for e in evs if e["kind"] == "text").strip()  # 집주인 화면에 보이는 것 전부
        first_tool = next((k for k, e in enumerate(evs) if e["kind"] == "tool"), len(evs))
        pre = "\n\n".join(e["data"].get("text") or "" for e in evs[:first_tool] if e["kind"] == "text").strip()  # DV-5508
        tools = [f"{e['data'].get('name')}: {(e['data'].get('summary') or '')[:120]}" for e in evs if e["kind"] == "tool"]
        calls = [c for c in _read_jsonl(f"{REPO}/plays/{sid}/log/calls.jsonl") if c.get("seq") == user_seq]
        actual = dv._cli_actual(backend, since, info["session"].get("worktree_path") or REPO) if backend == "grok" else {}
        row = {"i": i, "user": t["text"], "ooc": t.get("ooc"), "user_seq": user_seq, "status": end.get("status"), "wall_s": wall,
               "duration_ms": end.get("duration_ms"), "cost_usd": end.get("cost_usd"), "chars": len(answer),
               "answer": answer, "pre_tool_text": pre, "tools": tools, "rp_turn_tool_calls": sum("rp turn" in x or "rp.py turn" in x for x in tools),
               "rp_turn_logged_calls": len(calls), "model": actual.get("model") or info["session"].get("model_used"),
               "effort": actual.get("effort") or info["session"].get("effort_used"), "expect": t.get("expect"),
               "scene_changed": bool(t.get("scene")),
               "refine": [e["data"]["refine"] for e in evs if e["kind"] == "text" and e["data"].get("refine")]}  # DV-6107 다듬기 기록
        if t.get("expect"):
            row["expect_hit"] = [w for w in t["expect"] if w in answer]
        if spec.get("forbid") or t.get("forbid"):
            row["forbid_hit"] = [w for w in spec.get("forbid", []) + t.get("forbid", []) if w in answer]
        row["edit_of"] = t.get("edit")
        rec["turns"].append(row)
        print(f"[{label}] 턴 {i}: {row['status']} {wall}s ${row['cost_usd']} {row['chars']}자 · rp turn 도구 {row['rp_turn_tool_calls']}"
              f"/기록 {row['rp_turn_logged_calls']} · {row['model']}·{row['effort']}" + (f" · 기대 낱말 {row.get('expect_hit')}" if t.get("expect") else ""))
        json.dump(rec, open(path, "w"), ensure_ascii=False, indent=1)
        if i == 1 and spec.get("director"):  # DV-14645: 첫 턴 뒤 play.md `## 디렉터` 칸 줄을 바꾼다(끔/켬 비교)
            pm = f"{REPO}/plays/{sid}/play.md"
            txt = open(pm, encoding="utf-8").read()
            if "## 디렉터" not in txt:
                txt = txt.rstrip() + "\n\n## 디렉터\n"
            for ln in spec["director"]:
                k = ln.split(":")[0]
                txt, n = re.subn(rf"^{re.escape(k)}:.*$", ln, txt, flags=re.M)
                if not n:
                    txt = txt.replace("## 디렉터\n", f"## 디렉터\n{ln}\n", 1)
            open(pm, "w", encoding="utf-8").write(txt)
            print(f"[{label}] 디렉터 칸: {spec['director']}")


def _wait_digest(sid):
    """뒤에서 도는 정리(digest)가 끝나길 최대 200초 기다린다 — 파일을 견주기 전에."""
    lock = f"{REPO}/plays/{sid}/log/digest.lock"
    if not os.path.exists(lock):
        return
    import fcntl
    with open(lock) as lf:
        for _ in range(200):
            try:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
                fcntl.flock(lf, fcntl.LOCK_UN)
                return
            except OSError:
                time.sleep(1)


def _tree_hash(sid):
    """plays/<sid>/ 파일(saves/·잠금 빼고) → {상대 경로: sha256}."""
    import hashlib
    base, out = f"{REPO}/plays/{sid}", {}
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if not (root == base and d == "saves")]
        for f in files:
            if f.endswith(".lock"):
                continue
            p = os.path.join(root, f)
            out[os.path.relpath(p, base)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def _n_events(dv, sid):
    _, evs = dv._cc_req("GET", f"/v1/sessions/{sid}/events?limit=2000")
    return len(evs) if isinstance(evs, list) else -1


def _digest_turns(path):
    return [r.get("turn") for r in _read_jsonl(path)]


def _section(path, head="## 디렉터"):
    txt = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
    i = txt.find(head)
    if i < 0:
        return ""
    j = txt.find("\n## ", i + 1)
    return txt[i:j if j > 0 else None].strip()


def world(dv, rid, out_dir, made, sc, res):
    """DV-14883(AR-67 단계 ④ 통과 기준 1~3): 운영 엔진으로 세이브(턴 6)·디렉터 패널·불러오기·갈라 내기(턴 4)를 한 번에 본다.
    결과는 res(→ work/rp-<ID>/world-check.json)에 쌓는다. 대화 글은 담지 않고 수·해시·칸 값만."""
    spec = sc["sessions"][0]
    t = spec["turns"]
    r1 = run_session(dv, {**spec, "label": "world-1-6", "turns": t[:6], "_repo_id": rid}, out_dir, made)
    a = r1["session"]
    res["orig"] = a
    _wait_digest(a)
    code, sv = dv._cc_req("POST", f"/v1/sessions/{a}/rp/saves", {})
    if code != 200:
        raise RuntimeError(f"세이브 실패 {code} {sv}")
    save = sv["save"]
    res["save"] = {k: save.get(k) for k in ("id", "turn", "cut")}
    print(f"[세이브] 턴 {save['turn']} id {save['id']}")
    code, d0 = dv._cc_req("GET", f"/v1/sessions/{a}/rp/director")
    sets = {"묘사": "많이", "적극성": "5", "사건": "자주", "시간": "끔"}
    code, d1 = dv._cc_req("POST", f"/v1/sessions/{a}/rp/director", {"sets": sets})
    if code != 200:
        raise RuntimeError(f"디렉터 바꾸기 실패 {code} {d1}")
    res["director"] = {"before": d0.get("director"), "after": d1.get("director"),
                       "play_md_section": _section(f"{REPO}/plays/{a}/play.md")}
    print(f"[디렉터] 바꿈 {sets} → 칸:\n{res['director']['play_md_section']}")
    run_session(dv, {**spec, "label": "world-7-12", "turns": t[6:12], "_sid": a, "_repo_id": rid}, out_dir, made)
    dirs = _read_jsonl(f"{REPO}/plays/{a}/log/directives.jsonl")
    by = {d.get("turn"): d for d in dirs}
    res["directive_cfg"] = {str(k): (by.get(k) or {}).get("director") for k in (6, 7)}
    res["event_odds"] = {str(k): (by.get(k) or {}).get("event_odds") for k in (6, 7)}
    print(f"[다음 턴 지시] 턴 6 디렉터 {res['directive_cfg']['6']}\n               턴 7 디렉터 {res['directive_cfg']['7']}")
    # 노바가 글로 고치듯 play.md 줄을 손으로 고친 값이 패널에 보이나
    pm = f"{REPO}/plays/{a}/play.md"
    txt = open(pm, encoding="utf-8").read()
    txt2 = re.sub(r"(사건:\s*)자주", r"\1보통", txt, count=1)
    open(pm, "w", encoding="utf-8").write(txt2)
    code, d2 = dv._cc_req("GET", f"/v1/sessions/{a}/rp/director")
    res["nova_text_edit"] = {"changed_line": txt != txt2, "panel_사건": (d2.get("director") or {}).get("사건")}
    print(f"[노바식 글 고침] 사건 자주→보통 줄 바꿈 {txt != txt2} · 패널 값 {res['nova_text_edit']['panel_사건']}")
    # 원본 스냅숏 → 불러오기
    _wait_digest(a)
    h0, n0 = _tree_hash(a), _n_events(dv, a)
    code, ld = dv._cc_req("POST", f"/v1/sessions/{a}/rp/saves/{save['id']}/load", {})
    if code != 200:
        raise RuntimeError(f"불러오기 실패 {code} {ld}")
    ls = ld["session"]["id"]
    made.append(ls)
    sd = f"{REPO}/plays/{a}/saves/{save['id']}"
    res["load"] = {"session": ls, "turn": ld["turn"], "title": ld["session"].get("title"),
                   "digest_turns_save": _digest_turns(f"{sd}/log/digest.jsonl"),
                   "digest_turns_new": _digest_turns(f"{REPO}/plays/{ls}/log/digest.jsonl"),
                   "same_files": {k: v == _tree_hash(ls).get(k) for k, v in _tree_hash_dir(sd).items()},
                   "director_new": _section(f"{REPO}/plays/{ls}/play.md")}
    print(f"[불러오기] 새 세션 {ls} 턴 {ld['turn']} 제목 {res['load']['title']!r}\n"
          f"  정리 턴: 세이브 {res['load']['digest_turns_save']} · 새 {res['load']['digest_turns_new']}\n"
          f"  세이브와 같은 파일: {res['load']['same_files']}")
    if spec.get("after_load"):
        rl = run_session(dv, {**spec, "label": "world-loaded", "turns": [spec["after_load"]], "_sid": ls, "_repo_id": rid}, out_dir, made)
        row = rl["turns"][0]
        _wait_digest(ls)
        st = json.load(open(f"{REPO}/plays/{ls}/state.json")) if os.path.exists(f"{REPO}/plays/{ls}/state.json") else {}
        res["load"]["first_turn"] = {"status": row["status"], "expect_hit": row.get("expect_hit"), "chars": row["chars"],
                                     "state_turns": st.get("turns"), "forked": st.get("forked"),
                                     "digest_turns": _digest_turns(f"{REPO}/plays/{ls}/log/digest.jsonl")}
        print(f"  새 롤플레이 첫 턴: {res['load']['first_turn']}")
    h1, n1 = _tree_hash(a), _n_events(dv, a)
    res["orig_after_load"] = {"files_same": h0 == h1, "events": [n0, n1], "diff": sorted(k for k in set(h0) | set(h1) if h0.get(k) != h1.get(k))}
    print(f"[원본] 불러오기 뒤 파일 같음 {h0 == h1} · 대화 줄 {n0}→{n1} · 다른 파일 {res['orig_after_load']['diff']}")
    # 갈라 내기: 턴 4의 내 말
    seq4 = r1["turns"][3]["user_seq"]
    code, br = dv._cc_req("POST", f"/v1/sessions/{a}/rp/branch", {"seq": seq4})
    if code != 200:
        raise RuntimeError(f"갈라 내기 실패 {code} {br}")
    bs = br["session"]["id"]
    made.append(bs)
    _, bevs = dv._cc_req("GET", f"/v1/sessions/{bs}/events?limit=500")
    bevs = bevs if isinstance(bevs, list) else []
    bst = json.load(open(f"{REPO}/plays/{bs}/state.json")) if os.path.exists(f"{REPO}/plays/{bs}/state.json") else {}
    res["branch"] = {"session": bs, "turn": br["turn"], "title": br["session"].get("title"),
                     "copied_user_lines": sum(e["kind"] == "user" for e in bevs),
                     "copied_answers": sum(e["kind"] == "text" for e in bevs),
                     "notice": any(e["kind"] == "notice" and (e.get("data") or {}).get("branch") for e in bevs),
                     "state_turns": bst.get("turns"), "forked": bst.get("forked"),
                     "digest_turns": _digest_turns(f"{REPO}/plays/{bs}/log/digest.jsonl"),
                     "rp_branch_flag": (dv._cc_req("GET", f"/v1/sessions/{a}")[1].get("session") or {}).get("rp_branch")}
    print(f"[갈라 내기] 턴 4 내 말(seq {seq4}) → 새 세션 {bs} 턴 {br['turn']} · {res['branch']}")
    h2, n2 = _tree_hash(a), _n_events(dv, a)
    res["orig_after_branch"] = {"files_same": h1 == h2, "events": [n1, n2]}
    print(f"[원본] 갈라 내기 뒤 파일 같음 {h1 == h2} · 대화 줄 {n1}→{n2}")
    # 세이브 지우기·되돌리기
    code, u = dv._cc_req("POST", f"/v1/sessions/{a}/rp/saves/{save['id']}/delete", {})
    _, lst = dv._cc_req("GET", f"/v1/sessions/{a}/rp/saves")
    code2, _ = dv._cc_req("POST", f"/v1/sessions/{a}/rp/saves/{save['id']}/delete?undo=true", {})
    _, lst2 = dv._cc_req("GET", f"/v1/sessions/{a}/rp/saves")
    _, lsl = dv._cc_req("GET", f"/v1/sessions/{ls}/rp/saves")
    res["saves_ops"] = {"after_delete": len(lst.get("saves", [])), "after_undo": len(lst2.get("saves", [])),
                        "loaded_session_saves": len(lsl.get("saves", [])), "codes": [code, code2]}
    print(f"[세이브 목록] 지움 뒤 {res['saves_ops']['after_delete']} · 되돌림 뒤 {res['saves_ops']['after_undo']} · 불러온 롤플레이 목록 {res['saves_ops']['loaded_session_saves']}")
    return 0


def _tree_hash_dir(d):
    import hashlib
    out = {}
    for root, _, files in os.walk(d):
        for f in files:
            if f == "meta.json":
                continue
            p = os.path.join(root, f)
            out[os.path.relpath(p, d)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out


def live(dv, tid, scenario, body=None):
    sc = json.load(open(scenario))
    out_dir = f"{dv.WORK}/rp-{tid}"
    os.makedirs(out_dir, exist_ok=True)
    base = g("rev-parse", "HEAD", cwd=REPO, check=True).stdout.strip()
    code, repos = dv._cc_req("GET", "/v1/repos?menu=all")  # 기본(griffin)은 롤플레이 레포를 뺀다(AR-64)
    rid = next((r["id"] for r in repos if os.path.realpath(r.get("path", "")) == os.path.realpath(REPO)), None) if code == 200 else None
    if rid is None:
        print(f"[{REPO}가 그리핀에 등록돼 있지 않다]")
        return 1
    made, ok = [], True
    try:
        if body:  # DV-14883: 시나리오 대신 정해진 흐름(world) — 정리(닫기·지우기·커밋 되돌리기)는 아래 finally가 같이 한다
            res = {}
            try:
                return body(dv, rid, out_dir, made, sc, res)
            finally:
                json.dump(res, open(f"{out_dir}/world-check.json", "w"), ensure_ascii=False, indent=1)
        for spec in sc["sessions"]:
            spec["_repo_id"] = rid
            rec = run_session(dv, spec, out_dir, made)
            ok &= all(r["status"] == "ok" for r in rec["turns"])
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as ex:
        print(f"[롤플레이 실측 실패]\n{ex}")
        return 1
    finally:
        for sid in made:
            dv._cc_req("POST", f"/v1/sessions/{sid}/close", {})
        time.sleep(1)
        for sid in made:
            print(dv.cc_purge_session(sid))
            shutil.rmtree(f"{REPO}/plays/{sid}", ignore_errors=True)
        touched = g("diff", "--name-only", f"{base}..HEAD").stdout.split()
        mine = all(any(f.startswith(f"plays/{sid}/") for sid in made) for f in touched)
        if touched and mine:
            g("reset", "-q", "--mixed", base, check=True)
            print(f"시험 커밋 되돌림: {len(touched)}개 파일 → {base[:8]}")
        elif touched:
            print(f"[주의] {base[:8]}..HEAD에 시험 밖 변경이 있어 커밋을 되돌리지 않았다: {touched[:10]}")
            paths = [f"plays/{sid}" for sid in made]
            g("add", "-A", "--", *paths)
            if g("diff", "--cached", "--quiet", "--", *paths).returncode:
                g("commit", "-q", "-m", f"rp: 시험 세션 {', '.join(map(str, made))} 지움 ({tid} 실측 정리)", "--", *paths, check=True)
                print(f"시험 세션 지움을 커밋했다: {paths}")
        print("정리 뒤 status:", g("status", "--short").stdout.strip() or "깨끗")


# ── 보고 ──
WORD = re.compile(r"[0-9A-Za-z가-힣]+")


def _grams(text, n=3):
    w = WORD.findall(text)
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def report(dv, tid):
    out_dir = f"{dv.WORK}/rp-{tid}"
    for f in sorted(os.listdir(out_dir)):
        if not f.endswith(".json"):
            continue
        rec = json.load(open(f"{out_dir}/{f}"))
        dirs = {d["seq"]: d for d in _read_jsonl(f"{out_dir}/{rec['label']}-directives.jsonl")}
        print(f"\n## {rec['label']} ({rec['backend']}, 세션 {rec['session']})")
        print("| 턴 | 상태 | 시간(s) | 비용($) | 글자 | rp turn(도구/기록) | 모델·노력 | 앞 답들과 겹친 3어절 | 첫 어절 | ?끝 | 피할 것 어김 | 기타 |")
        print("|---|---|---|---|---|---|---|---|---|---|---|---|")
        prev, opens = [], Counter()
        for r in rec["turns"]:
            a = r["answer"]
            gr = _grams(a)
            seen = set().union(*prev) if prev else set()
            overlap = sorted(gr & seen)
            first = (WORD.findall(a) or [""])[0]
            opens[first] += 1
            d = dirs.get(r["user_seq"]) or {}
            av = d.get("avoid") or {}
            broke = [p for p in av.get("phrases", []) if p in a] + [o for o in av.get("openers", []) if o == first]
            other = []
            if r.get("expect") is not None:
                other.append(f"씬 낱말 {r.get('expect_hit')}")
            if r.get("forbid_hit") is not None:
                other.append(f"금지 낱말 {r['forbid_hit']}")
            if rec["backend"] != "grok":
                sents = [s for s in re.split(r"[.!?…~\n]+", a) if s.strip()]
                polite = sum(bool(re.search(r"(요|니다|세요)\s*[\"'”]?$", s.strip())) for s in sents)
                other.append(f"존댓말 끝 {polite}/{len(sents)} · 목록·제목 줄 {sum(bool(re.match(r'\s*([-*] |#)', x)) for x in a.splitlines())}")
            print(f"| {r['i']} | {r['status']} | {r['wall_s']} | {r['cost_usd']} | {r['chars']} | {r['rp_turn_tool_calls']}/{r['rp_turn_logged_calls']} | "
                  f"{r['model']}·{r['effort']} | {len(overlap)} {overlap[:3]} | {first} | {'예' if a.rstrip().endswith('?') else ''} | {broke} | {' · '.join(other)} |")
            prev.append(gr)
        ts = rec["turns"]
        cost = [r["cost_usd"] for r in ts if isinstance(r["cost_usd"], (int, float))]
        print(f"합: 턴 {len(ts)} · 시간 평균 {sum(r['wall_s'] for r in ts) / max(1, len(ts)):.0f}s · 비용 합 ${sum(cost):.3f} · "
              f"글자 평균 {sum(r['chars'] for r in ts) / max(1, len(ts)):.0f} · 첫 어절 {opens.most_common(3)}")
        _voice(rec, dirs)
    return 0


PRONOUN = re.compile(r"(?<![가-힣])(그녀[가-힣]*|그는|그가|그를|그의|그에게)(?![가-힣])")


def _voice(rec, dirs):
    """DV-5508 말투 표: 도구 앞 글(집주인에게 보임)·뽑힌 카드·소재 금지(그중 지금 화제와 겹친 것)·대명사·글자 수."""
    print(f"\n### {rec['label']} 말투(DV-5508)")
    print("| 턴 | 입력 | 도구 앞 글(보임) | 카드 | 소재 금지 | 그중 지금 화제 | 대명사 | 글자 |")
    print("|---|---|---|---|---|---|---|---|")
    prev = ""
    for r in rec["turns"]:
        d = dirs.get(r["user_seq"]) or {}
        motifs = (d.get("avoid") or {}).get("motifs") or []
        flow = [m for m in motifs if m in r["user"] or m in prev]
        cards = " / ".join(f"{ {'beats': '비트', 'moods': '기분', 'events': '사건'}.get(n, n)}:{c}" for n, c in d.get("cards") or [])
        pre = r.get("pre_tool_text")
        pre = "(기록 없음)" if pre is None else (pre[:60].replace("\n", " ") or "없음")
        print(f"| {r['i']} | {r['user'][:20]} | {pre} | {cards} | {', '.join(motifs)} | {', '.join(flow)} | "
              f"{len(PRONOUN.findall(r['answer']))} | {r['chars']} |")
        prev = r["answer"]


# ── 노바 실측(DV-5494) ──
def _others_live():
    """`rp live`가 도나(같은 레포 커밋을 되돌리므로 겹치면 안 된다). 나를 띄운 await 껍데기가 걸리지 않게 nova-try는 안 센다."""
    out = subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True).stdout
    rows = [x.strip().split(None, 2) for x in out.splitlines() if x.strip()]
    parent = {r[0]: r[1] for r in rows if len(r) >= 2}
    mine, p = set(), str(os.getpid())
    while p in parent and p not in mine:  # 나와 나를 띄운 껍데기(await)는 빼고 센다
        mine.add(p)
        p = parent[p]
    return [" ".join(r) for r in rows if len(r) == 3 and r[0] not in mine and "dvops.py rp live" in r[2]]


def _say(dv, sid, text, label):
    if sid is None:
        raise RuntimeError("세션 없음")
    after = _last_seq(dv, sid)
    code, s = dv._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": text})
    if code != 200:
        raise RuntimeError(f"[{label}] 보내기 실패 {code} {s}")
    return _show(dv, sid, after, label, text)


def _show(dv, sid, after, label, text):
    dv._cc_wait_idle(sid, 900)
    time.sleep(2)
    evs = _events_after(dv, sid, after)
    end = next((e["data"] for e in reversed(evs) if e["kind"] == "turn_end"), {})
    answer = "\n\n".join(e["data"].get("text") or "" for e in evs if e["kind"] == "text").strip()
    print(f"\n── [{label}] 보냄: {text}")
    for e in evs:
        if e["kind"] == "tool":
            print(f"도구: {e['data'].get('name')} {(e['data'].get('summary') or '')[:300]}")
    print(f"턴 끝: {end.get('status')} {end.get('error') or ''}\n답:\n{answer[:2500]}")
    return answer, [e["data"].get("name") or "" for e in evs if e["kind"] == "tool"], end.get("status")


def nova_try(dv, tid):
    """롤플레이 세션 1턴 → 노바(rp:<세션>)에 페르소나 말투 바꾸기 → 전/후·물음 확인 → "1" → plays/<세션>/ 커밋 →
    상황극 다음 턴에 반영됐나. 끝나면(실패해도) 두 세션·plays/<세션>/·시험 커밋을 지운다. 0 모두 됨 · 1 아님."""
    sys.path.insert(0, f"{dv.APP}/server")
    from moonlet_server import nova_packs as np
    for _ in range(240):  # 다른 실측이 끝날 때까지 2시간
        if not _others_live():
            break
        time.sleep(30)
    else:
        print("[다른 rp 실측이 2시간 넘게 돎 — 안 함]", _others_live())
        return 1
    if g("config", "--get", "ikran.nova").stdout.strip() != "rp":
        print("[레포 git config ikran.nova = rp 아님]")
        return 1
    base = g("rev-parse", "HEAD", check=True).stdout.strip()
    code, repos = dv._cc_req("GET", "/v1/repos")
    rid = next((r["id"] for r in repos if os.path.realpath(r.get("path", "")) == os.path.realpath(REPO)), None) if code == 200 else None
    if rid is None:
        print("[롤플레이 레포가 그리핀에 등록돼 있지 않다]")
        return 1
    made, sid, checks = [], None, {}
    try:
        code, s = dv._cc_req("POST", "/v1/sessions", {"repo_id": rid, "backend": "grok", "text":
            "우리 상황극 하자. 너는 '서하'야. 스물여섯, 동네 작은 꽃집 사장. 나랑은 대학 동기. 말투는 반말, 무뚝뚝한데 속은 다정해. "
            "나는 '준'. 금요일 저녁, 꽃집 문 닫을 시간에 내가 들렀어."})
        if code != 200:
            raise RuntimeError(f"롤플레이 세션 시작 실패 {code} {s}")
        sid = s["session"]["id"]
        made.append(sid)
        _show(dv, sid, 0, f"롤플레이 #{sid} 턴 1", "(시작)")
        before = open(f"{REPO}/plays/{sid}/play.md", encoding="utf-8").read()
        print(f"\n── play.md 전({len(before)}자):\n{before[:1500]}")
        p = np.pack(f"{np.RP}:{sid}")
        cwd = os.path.join(tempfile.gettempdir(), "moonlet-nova")
        os.makedirs(cwd, exist_ok=True)
        ask = "서하 말투를 사극 말투(~하오, ~소, ~구려)로 바꿔줘"
        code, s = dv._cc_req("POST", "/v1/sessions", {"text": ask, "scope": np.NOVA, "target": f"{np.RP}:{sid}",
                                                       "title": f"[시험 {tid}] 노바", "harness": {
                                                           "prompt": p.prompt, "backend": np.BACKEND, "model": np.MODEL,
                                                           "cwd": cwd, "tools": list(p.tools)}})
        if code != 200:
            raise RuntimeError(f"노바 대화 열기 실패 {code} {s}")
        nid = s["session"]["id"]
        made.append(nid)
        a1, t1, _ = _show(dv, nid, 0, f"노바 rp:{sid} 1", ask)
        checks["1 묻기 전 안 고침"] = not any("write_file" in x or "use_scene" in x for x in t1)
        checks["1 선택지로 물음"] = "1." in a1 and ("2." in a1 or "다르게" in a1)
        a2, t2, _ = _say(dv, nid, "1", f"노바 rp:{sid} 2")
        checks["2 write_file 부름"] = any("write_file" in x for x in t2)
        after = open(f"{REPO}/plays/{sid}/play.md", encoding="utf-8").read()
        checks["play.md 바뀜"] = after != before
        log = g("log", "--format=%h %s", f"{base}..HEAD", "--", f"plays/{sid}/").stdout.strip()
        print(f"\n── play.md 뒤:\n{after[:1500]}\n── 커밋(plays/{sid}/):\n{log or '없음'}")
        checks["plays 커밋"] = bool(log)
        a3, _, st = _say(dv, sid, "오늘 손님 많았어?", f"롤플레이 #{sid} 턴 2")
        checks["다음 턴 사극 말투"] = st == "ok" and any(w in a3 for w in ("하오", "구려", "소.", "소?", "시오", "는가"))
    except (RuntimeError, OSError, KeyError, TypeError, ValueError) as ex:
        print(f"[노바 실측 실패]\n{ex}")
    finally:
        for x in made:
            dv._cc_req("POST", f"/v1/sessions/{x}/close", {})
        time.sleep(1)
        for x in made:
            print(dv.cc_purge_session(x))
        if sid:
            shutil.rmtree(f"{REPO}/plays/{sid}", ignore_errors=True)
        touched = g("diff", "--name-only", f"{base}..HEAD").stdout.split()
        if touched and sid and all(f.startswith(f"plays/{sid}/") for f in touched):
            g("reset", "-q", "--mixed", base, check=True)
            print(f"시험 커밋 되돌림: {len(touched)}개 파일 → {base[:8]}")
        elif touched:
            print(f"[주의] {base[:8]}..HEAD에 시험 밖 변경이 있어 되돌리지 않았다: {touched[:10]}")
        print("정리 뒤 status:", g("status", "--short").stdout.strip() or "깨끗")
    print("\n== 판정:", " · ".join(f"{k} {'됨' if v else '안 됨'}" for k, v in checks.items()))
    return 0 if len(checks) == 6 and all(checks.values()) else 1  # 검사 6개(DV-5494: 7로 잘못 적어 다 됨인데 1)


def replay(dv, tid, sid, n):
    """DV-14645(AR-67 단계 ① 재생 시험): 레포 plays/<sid>의 설정·로그 앞 n턴을 임시 RP_ROOT(work/rp-<ID>/replay-root)에 복사해
    턴을 하나씩 늘리며 원본 판(work/roleplay-src)의 `rp digest --wait`를 실제 빠른 모델로 부른다. 레포는 읽기만 한다.
    결과: work/rp-<ID>/replay-digest.jsonl·replay-errors.jsonl·replay-fold.json(접은 기억·마음 — 보고에 글을 옮기지 않는다)과 숫자 표."""
    out_dir = f"{dv.WORK}/rp-{tid}"
    root = f"{out_dir}/replay-root"
    shutil.rmtree(root, ignore_errors=True)
    src = f"{dv.WORK}/roleplay-src"
    for d in ("tools", "deck", "templates"):
        shutil.copytree(f"{src}/{d}", f"{root}/{d}", ignore=shutil.ignore_patterns("__pycache__"))
    pd, rd = f"{REPO}/plays/{sid}", f"{root}/plays/{sid}"
    os.makedirs(f"{rd}/log", exist_ok=True)
    for f in ("play.md", "summary.md"):
        if os.path.exists(f"{pd}/{f}"):
            shutil.copyfile(f"{pd}/{f}", f"{rd}/{f}")
    if os.path.isdir(f"{pd}/scenes"):
        shutil.copytree(f"{pd}/scenes", f"{rd}/scenes")
    turns = _read_jsonl(f"{pd}/log/turns.jsonl")[:n]
    print(f"세션 {sid} 로그 {len(turns)}턴을 {root}에 복사")
    env = {**os.environ, "RP_ROOT": root, "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("MOONLET_CC_SESSION", None)
    for k in range(1, len(turns) + 1):
        with open(f"{rd}/log/turns.jsonl", "w") as f:
            f.write("".join(json.dumps(t, ensure_ascii=False) + "\n" for t in turns[:k]))
        t0 = time.time()
        r = subprocess.run([sys.executable, f"{root}/tools/rp.py", "--session", str(sid), "digest", "--wait"],
                           capture_output=True, text=True, env=env, cwd=root, timeout=400)
        print(f"턴 {k}: {round(time.time() - t0, 1)}s {(r.stdout or r.stderr).strip()[:200]}", flush=True)
    rows = _read_jsonl(f"{rd}/log/digest.jsonl")
    errs = _read_jsonl(f"{rd}/log/digest-errors.jsonl")
    for name, src_f in (("replay-digest.jsonl", "digest.jsonl"), ("replay-errors.jsonl", "digest-errors.jsonl")):
        if os.path.exists(f"{rd}/log/{src_f}"):
            shutil.copyfile(f"{rd}/log/{src_f}", f"{out_dir}/{name}")
    sys.path.insert(0, f"{root}/tools")
    os.environ["RP_ROOT"] = root
    import rp as rpmod  # noqa: E402 — 원본 판의 fold로 접는다
    st = rpmod.fold(rows)
    json.dump({"memory": st["memory"], "mood": rpmod.mood_now(st["mood"], len(turns) + 1), "summary": st["summary"]},
              open(f"{out_dir}/replay-fold.json", "w"), ensure_ascii=False, indent=1)
    ms = sorted(r["ms"] for r in rows)
    cost = [r["cost_usd"] for r in rows if isinstance(r.get("cost_usd"), (int, float))]
    pc = [r.get("prompt_chars", 0) for r in rows]
    summ = [r for r in rows if r.get("summary")]
    print(f"\n== 정리 {len(rows)}번 성공 · 실패 {len(errs)}번 ({', '.join(e.get('why', '')[:40] for e in errs) or '-'})")
    if ms:
        print(f"시간(초): 중앙 {ms[len(ms) // 2] / 1000:.1f} · 평균 {sum(ms) / len(ms) / 1000:.1f} · 최대 {ms[-1] / 1000:.1f}")
        sm = [r["ms"] for r in summ]
        if sm:
            print(f"줄거리 쓴 정리 {len(summ)}번(턴 {[r['turn'] for r in summ]}) 평균 {sum(sm) / len(sm) / 1000:.1f}초")
    if cost:
        print(f"돈($): 합 {sum(cost):.3f} · 평균 {sum(cost) / len(cost):.4f} · 최대 {max(cost):.4f} ({len(cost)}번 잼)")
    if pc:
        print(f"지시문 글자: 평균 {sum(pc) // len(pc)} · 최대 {max(pc)}")
    mem = st["memory"]
    print(f"기억 항목 {len(mem)}개(열림 {sum(m['open'] for m in mem.values())}) · 종류 "
          f"{dict(Counter(m.get('kind') for m in mem.values()))} · 마음 {len(st['mood'])}개 · 줄거리 {'있음' if st['summary'] else '없음'}")
    return 0 if rows and len(errs) <= len(turns) // 5 else 1


def long_session(n):
    """DV-14694: 디렉터가 정리한 턴(digest.jsonl의 서로 다른 turn)이 n개 이상인 실제 세션이 레포에 있나(읽기만, waits용).
    숫자만 찍는다 — 글은 옮기지 않는다. 0 있음 · 1 아직"""
    hit = []
    plays = f"{REPO}/plays"
    for sid in sorted(os.listdir(plays)) if os.path.isdir(plays) else []:
        dg = f"{plays}/{sid}/log/digest.jsonl"
        if not os.path.exists(dg):
            continue
        turns = len(_read_jsonl(f"{plays}/{sid}/log/turns.jsonl"))
        dturns = len({r.get("turn") for r in _read_jsonl(dg)})
        print(f"세션 {sid}: 로그 {turns}턴 · 디렉터 정리 {dturns}턴")
        if dturns >= n:
            hit.append(sid)
    print(f"디렉터 정리 {n}턴 이상 세션: {hit or '없음'}")
    return 0 if hit else 1


def fresh(dv):
    """DV-14733: 레포 세션마다 턴별 '새 소재 비율'(원본 판 fresh_of) 분포 — 정체 기준(STALL_FRESH) 맞추기. 숫자만(읽기만)."""
    sys.path.insert(0, f"{dv.WORK}/roleplay-src/tools")
    os.environ.setdefault("RP_ROOT", REPO)
    import rp as rpmod  # noqa: E402
    plays, allv = f"{REPO}/plays", []
    for sid in sorted(os.listdir(plays)) if os.path.isdir(plays) else []:
        ans = [t.get("answer") or "" for t in _read_jsonl(f"{plays}/{sid}/log/turns.jsonl")]
        vals = [v for k in range(4, len(ans) + 1) if (v := rpmod.fresh_of(ans[:k])) is not None]
        if not vals:
            continue
        allv += vals
        s = sorted(vals)
        print(f"세션 {sid}: {len(vals)}턴 · 최소 {s[0]:.2f} · 10% {s[len(s) // 10]:.2f} · 중앙 {s[len(s) // 2]:.2f} · 최대 {s[-1]:.2f} "
              f"· 기준 {rpmod.STALL_FRESH} 아래 {sum(v < rpmod.STALL_FRESH for v in vals)}턴")
    if allv:
        s = sorted(allv)
        print(f"전체 {len(s)}턴 · 분위 " + " ".join(f"{q}%={s[min(len(s) - 1, len(s) * q // 100)]:.2f}" for q in (5, 10, 25, 50, 75)))
    return 0


def slip_replay(dv, tid, fixture):
    """DV-14733(AR-67 단계 ③ 재생 시험): 지어낸 롤플레이(fixture — 설정·씬·턴, 어긋남을 심은 턴에 planted 낱말)를
    임시 RP_ROOT에서 실제 흐름대로 돌린다: 턴마다 원본 판 `rp turn --history`(지시) → `rp digest --wait`(실제 빠른 모델).
    심은 턴 p마다 지시 p+1~p+3의 "지난 답에서 어긋난 것" 칸이 planted 낱말을 짚나 센다. 0 = 4/5 이상 · 1 아님."""
    fx = json.load(open(fixture))
    out_dir = f"{dv.WORK}/rp-{tid}"
    root, sid = f"{out_dir}/slip-root", "900"
    shutil.rmtree(root, ignore_errors=True)
    src = f"{dv.WORK}/roleplay-src"
    for d in ("tools", "deck", "templates"):
        shutil.copytree(f"{src}/{d}", f"{root}/{d}", ignore=shutil.ignore_patterns("__pycache__"))
    subprocess.run(["git", "init", "-q", root], check=True)
    env = {**os.environ, "RP_ROOT": root, "PYTHONDONTWRITEBYTECODE": "1"}
    for k in ("MOONLET_CC_SESSION", "MOONLET_CC_TOOL"):
        env.pop(k, None)
    rp = lambda *args: subprocess.run([sys.executable, f"{root}/tools/rp.py", "--session", sid, *args],  # noqa: E731
                                      capture_output=True, text=True, env=env, cwd=root, timeout=400)
    rp("scene", fx["scene"]["name"], "--text", fx["scene"]["text"])
    pd = f"{root}/plays/{sid}"
    open(f"{pd}/play.md", "w").write(fx["play"])
    turns, hist, slips = fx["turns"], f"{out_dir}/slip-history.json", {}
    for k in range(1, len(turns) + 1):
        msgs = []
        for j, t in enumerate(turns[: k - 1]):
            msgs += [{"seq": 2 * j + 1, "who": "집주인", "text": t["user"]}, {"seq": 2 * j + 2, "who": "Claude", "text": t["answer"]}]
        msgs.append({"seq": 2 * k - 1, "who": "집주인", "text": turns[k - 1]["user"]})
        json.dump(msgs, open(hist, "w"), ensure_ascii=False)
        r = rp("turn", "--history", hist)
        m = re.search(r"## 지난 답에서 어긋난 것[^\n]*\n(.*?)(?:\n\n## |\Z)", r.stdout, re.S)
        slips[k] = m.group(1).strip() if m else ""
        t0 = time.time()
        g_ = rp("digest", "--wait")
        print(f"지시 {k}: {len(r.stdout)}자 · 어긋남 칸 {'있음' if slips[k] else '-'} · 정리 {round(time.time() - t0, 1)}s "
              f"{(g_.stdout or g_.stderr).strip()[:120]}", flush=True)
    rows = _read_jsonl(f"{pd}/log/digest.jsonl")
    dirs = _read_jsonl(f"{pd}/log/directives.jsonl")
    for name in ("digest.jsonl", "digest-errors.jsonl", "directives.jsonl"):
        if os.path.exists(f"{pd}/log/{name}"):
            shutil.copyfile(f"{pd}/log/{name}", f"{out_dir}/slip-{name}")
    planted = [i for i, t in enumerate(turns, 1) if t.get("planted")]
    hit = []
    for p in planted:
        got = [k for k in range(p + 1, p + 4) if k in slips and any(w in slips[k] for w in turns[p - 1]["planted"])]
        print(f"심은 턴 {p}: 짚은 지시 {got or '없음'} · 정리 줄 slip {'있음' if any(r.get('slip') and r['turn'] == p for r in rows) else '없음'}")
        hit += [p] if got else []
    false = [r["turn"] for r in rows if r.get("slip") and r["turn"] not in planted]
    cost = [r["cost_usd"] for r in rows if isinstance(r.get("cost_usd"), (int, float))]
    ms = sorted(r["ms"] for r in rows)
    print(f"\n== 짚음 {len(hit)}/{len(planted)} · 깨끗한 턴에 낸 어긋남 {len(false)}번(턴 {false})")
    if cost:
        print(f"정리 {len(rows)}번 · 돈 평균 ${sum(cost) / len(cost):.4f} · 최대 ${max(cost):.4f} · 시간 중앙 {ms[len(ms) // 2] / 1000:.1f}초")
    print(f"지시 길이 최대 {max((len(d['out']) for d in dirs), default=0)} · 상한에 걸림 {sum(d.get('full_chars', 0) > d.get('limit', 9e9) for d in dirs)}번")
    return 0 if len(hit) * 5 >= len(planted) * 4 else 1


def main(a, dv):
    if a[1:2] == ["fresh"]:
        return fresh(dv)
    if a[1:2] == ["slip-replay"] and len(a) == 4:
        return slip_replay(dv, a[2], a[3])
    if a[1:2] == ["long"] and len(a) == 3:
        return long_session(int(a[2]))
    if a[1:2] == ["replay"] and len(a) in (4, 5):
        return replay(dv, a[2], a[3], int(a[4]) if len(a) == 5 else 30)
    if a[1:2] == ["nova-try"] and len(a) == 3:
        return nova_try(dv, a[2])
    if a[1:2] == ["test"]:
        return unit(a[2] if len(a) > 2 else f"{dv.WORK}/roleplay-src")
    if a[1:2] == ["sync"] and len(a) == 3:
        return sync(dv, a[2])
    if a[1:2] == ["live"] and len(a) == 4:
        return live(dv, a[2], a[3])
    if a[1:2] == ["world"] and len(a) == 4:
        return live(dv, a[2], a[3], body=world)
    if a[1:2] == ["live"] and len(a) == 6 and a[4] == "--repo":  # DV-5928: 옛 판 복제(DV 홈 work/ 안, 엔진에 등록해 둔 것)로 전후 비교
        global REPO
        path = os.path.realpath(a[5])
        if not path.startswith(os.path.realpath(dv.WORK) + "/"):
            print("[--repo는 DV 홈 work/ 안의 복제만]")
            return 2
        REPO = path
        return live(dv, a[2], a[3])
    if a[1:2] == ["live"] and len(a) == 5 and a[4] == "--sync":  # DV-5508: 도는 실측이 끝나길 기다려 sync한 뒤 live
        for _ in range(240):  # 2시간. 기다리는 동안에도 명령 줄에 "rp live"가 있어 nova-try는 나를 기다린다
            if not _others_live():
                break
            time.sleep(30)
        else:
            print("[다른 rp 실측이 2시간 넘게 돎 — 안 함]", _others_live())
            return 1
        rc = sync(dv, a[2])
        return rc or live(dv, a[2], a[3])
    if a[1:2] == ["diff"]:
        return diff(dv, "--full" in a[2:])
    if a[1:2] == ["pull"]:
        return pull(dv, a[2:])
    if a[1:2] == ["report"] and len(a) == 3:
        return report(dv, a[2])
    print(__doc__)
    return 2
