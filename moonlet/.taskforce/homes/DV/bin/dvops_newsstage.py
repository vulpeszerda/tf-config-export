"""DV-1905: 브리핑 한도 회차에 다시 만들기 규칙을 대 보기 + 순위·카드 글·번역 단계를 에이전트마다 시험 호출.

  news-ai retries                       — 한도로 실패한 회차마다 retry_at(배포 클론 코드 그대로) 판정, 실제 다시 만든 기록, 그 회차 기사가 어느 회차에 들어갔나
  news-ai stage-prompts                 — 마지막 성공 회차 자료로 rank·write·translate 글을 work/newsai/stage-<단계>.json에 만든다(배포 클론 코드)
  news-ai stage <단계> <이름표…>         — 이름표(codex kimi-low kimi-default grok-low grok-medium)를 나란히 한 번씩. 420초에 끊고, 셸을 부르면 바로 끊는다
  news-ai stage-judge <단계> <이름표>    — 남은 원출력을 실제 코드(Pipeline.rank·write, translate_one)로 다시 판정
운영 DB는 mode=ro, 구성 파일은 읽기만(load_config는 파일을 쓸 수 있어 부르지 않는다).
"""
import json
import os
import re
import signal
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor

LIMIT = 420  # news/ai.py ClaudeCli.timeout
SHELL = re.compile(r"shell|bash|exec|command|terminal|run_|powershell", re.I)
LABELS = {"codex": ("codex", None), "kimi-low": ("kimi", "low"), "kimi-default": ("kimi", None),
          "grok-low": ("grok", "low"), "grok-medium": ("grok", "medium")}

COMMON = r'''
import copy, json, re, sys
from datetime import datetime, timedelta, UTC
from types import SimpleNamespace as N
from sqlalchemy import select, func
from moonlet_server.db import Database
from moonlet_server.news.ai import AiError, ClaudeCli, parse_json_answer
from moonlet_server.news.config import DEFAULT_CONFIG
from moonlet_server.news.models import NewsArticle, NewsIssue, NewsRun, NewsRunItem, NewsTranslation
from moonlet_server.news import pipeline as P, scheduler as S, translate as T
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
cfg = copy.deepcopy(DEFAULT_CONFIG)
cfg.update({k: v for k, v in json.load(open("/Users/stella/srv/moonlet/data/news/config.json", encoding="utf-8")).items() if k in cfg})

class Fake:
    """ask를 받아 글을 모으고, 줄 답이 있으면 그 답을 준다."""
    def __init__(self, answers=None):
        self.prompts, self.answers = [], answers
    def ask(self, stage, model, system, prompt):
        self.prompts.append({"stage": stage, "model": model, "system": system, "prompt": prompt})
        return self.answers if self.answers is not None else {}

def last_ok(s):
    return s.scalars(select(NewsRun).where(NewsRun.status == "ok").order_by(NewsRun.slot_at.desc()).limit(1)).one()

def chosen_of(s, run, ai):
    p = P.Pipeline(db, cfg, None, ai, now=run.started_at)
    return p, p.adjust(s, run.slot_at)

def for_write(s, run, ai):
    """그 회차가 카드 글을 쓴 이슈(그때 생기거나 진전됨)를 쓰기 전 모습으로 되돌린다(메모리에서만)."""
    p, chosen = chosen_of(s, run, ai)
    items = {i.issue_id: i.score for i in s.scalars(select(NewsRunItem).where(NewsRunItem.run_id == run.id))}
    ranked = sorted(((i, items[i.id]) for i, _ in chosen if i.id in items), key=lambda t: -t[1])
    for i, _ in ranked:
        if abs((i.last_progress_at - run.started_at).total_seconds()) < 120:
            i.text_version = i.version - 1
            if i.version == 1:
                i.title_ko = None
        else:
            i.text_version = i.version
    return p, ranked

def for_translate(s, run):
    items = list(s.scalars(select(NewsRunItem.issue_id).where(NewsRunItem.run_id == run.id).order_by(NewsRunItem.rank)))
    p = P.Pipeline(db, cfg, None, Fake(), now=run.started_at)
    arts = p._issue_articles(s, items)
    reps = [P.representative(arts.get(i, []), p.trust) for i in items]
    reps = [a for a in reps if a is not None and T.foreign(a.title) and len(a.body or "") >= 200]
    return reps
'''

RETRIES = COMMON + r'''
kst = lambda d: (d + timedelta(hours=9)).strftime("%m-%d %H:%M:%S") if d else None
print("구성", {k: cfg[k] for k in ("slots", "lead_minutes", "catchup_minutes", "open_hours", "per_source_max", "min_score", "models")})
with db.open() as s:
    runs = list(s.scalars(select(NewsRun).order_by(NewsRun.slot_at)))
    def which(at):
        best = min(runs, key=lambda r: abs((r.started_at - at).total_seconds()))
        return f"회차 {best.id}" if abs((best.started_at - at).total_seconds()) < 180 else kst(at)
    for k, r in enumerate(runs):
        if r.error_kind != "limit" and not (r.stats or {}).get("retry"):
            mine = list(s.scalars(select(NewsArticle).where(NewsArticle.fetched_at >= r.started_at - timedelta(seconds=30), NewsArticle.fetched_at <= r.started_at + timedelta(seconds=30))))
            print(f"\n(비교) 회차 {r.id} 기준 {kst(r.slot_at)} {r.status}/{r.error_kind}: 받은 새 기사 {len(mine)} · 안 묶인 것 {sum(1 for a in mine if not a.scored_at)}")
            continue
        end = r.finished_at or r.started_at
        parsed = ClaudeCli.resets_at(r.error or "", end.replace(tzinfo=UTC))
        real = (r.stats or {}).get("resets_at")
        print(f"\n회차 {r.id} 기준 {kst(r.slot_at)} 시작 {kst(r.started_at)} 끝 {kst(end)} · {r.status}/{r.error_kind} · 글에서 읽은 풀리는 시각 {kst(parsed)} · stats.resets_at {real} · retry {(r.stats or {}).get('retry')}")
        if parsed:
            fake = N(status="failed", error_kind="limit", stats={"resets_at": parsed.isoformat()}, slot_at=r.slot_at)
            now = end.replace(tzinfo=UTC)
            at = S.retry_at(fake, now, cfg)
            follow = S.next_start(r.slot_at.replace(tzinfo=UTC) - timedelta(minutes=cfg["lead_minutes"]), cfg)
            would = parsed.replace(tzinfo=UTC) + S.RETRY_DELAY
            nxt = runs[k + 1] if k + 1 < len(runs) else None
            print("  판정:", "다시 만든다" if at else "안 만든다", "· 만들 시각", kst(would.replace(tzinfo=None)), "· 다음 회차 시작", kst(follow.astimezone(UTC).replace(tzinfo=None)),
                  "· 남는 분", round((follow - max(would, now)).total_seconds() / 60), "· 실제 다음 기록", nxt and f"회차 {nxt.id} 시작 {kst(nxt.started_at)} {nxt.status}/{nxt.error_kind}")
        lo, hi = r.started_at - timedelta(seconds=30), r.started_at + timedelta(seconds=30)
        arts = list(s.scalars(select(NewsArticle).where(NewsArticle.fetched_at >= lo, NewsArticle.fetched_at <= hi)))
        by = {}
        for a in arts:
            key = which(a.scored_at) if a.scored_at else "아직 안 묶음"
            by.setdefault(key, []).append(a)
        print(f"  이 회차가 받은 새 기사 {len(arts)}건 →", {k2: len(v) for k2, v in by.items()})
        for key, v in by.items():
            if key == "아직 안 묶음":
                nxt_open = S.next_start(datetime.now(UTC), cfg).astimezone(UTC).replace(tzinfo=None) - timedelta(hours=cfg["open_hours"])
                per = {}
                for a in v:
                    per[a.perspective] = per.get(a.perspective, 0) + 1
                print("    안 묶인 것 관점별", per, "· 다음 회차가 시작할 때 36시간을 넘는 것(아주 빠짐)", sum(1 for a in v if a.fetched_at < nxt_open))
            old = max(((a.scored_at or P.utcnow()) - a.fetched_at).total_seconds() / 3600 for a in v)
            print(f"    {key}: 기사가 기다린 시간 최대 {old:.1f}시간 · 이슈에 붙음 {sum(1 for a in v if a.issue_id)} · 36시간 넘김 {sum(1 for a in v if not a.scored_at and (P.utcnow()-a.fetched_at) > timedelta(hours=cfg['open_hours']))}")
    print("\n[안 묶인 기사]", "지금(UTC)", P.utcnow())
    for per, n, lo, hi in s.execute(select(NewsArticle.perspective, func.count(), func.min(NewsArticle.fetched_at), func.max(NewsArticle.fetched_at))
                                    .where(NewsArticle.scored_at.is_(None)).group_by(NewsArticle.perspective)):
        live = s.scalar(select(func.count()).where(NewsArticle.perspective == per, NewsArticle.scored_at.is_(None),
                        NewsArticle.fetched_at >= P.utcnow() - timedelta(hours=cfg["open_hours"])))
        print(f"  {per}: 모두 {n} · 36시간 안 {live} · 가장 오래된 {kst(lo)} · 최근 {kst(hi)}")
    print("[성공 회차의 관점별 묶은 기사 수 — 150이면 상한]")
    for r in runs:
        if r.status == "ok":
            print(f"  회차 {r.id} {kst(r.slot_at)}:", {k3: v.get("articles") for k3, v in ((r.stats or {}).get("perspectives") or {}).items()})
'''

PROMPTS = COMMON + r'''
out = {}
with db.open() as s, s.no_autoflush:
    run = last_ok(s)
    ai = Fake()
    p, chosen = chosen_of(s, run, ai)
    p.rank(s, chosen)
    out["rank"] = {**ai.prompts[0], "run": run.id, "n": len(chosen)}
    s.rollback()
with db.open() as s, s.no_autoflush:
    run = last_ok(s)
    ai = Fake()
    p, ranked = for_write(s, run, ai)
    p.write(s, ranked)
    best = max(ai.prompts, key=lambda x: len(x["prompt"]))  # 나란히 불려 차례가 섞인다 — 가장 큰 묶음
    out["write"] = {**best, "run": run.id, "n": len(json.loads(best["prompt"])["issues"]), "batches": len(ai.prompts)}
    s.rollback()
with db.open() as s, s.no_autoflush:
    run = last_ok(s)
    reps = for_translate(s, run)
    sizes = sorted(len(a.body) for a in reps)
    a = max(reps, key=lambda a: len(a.body))
    segs, _, cut = T._segments(T.body_blocks(a.body))
    out["translate"] = {"stage": "translate", "system": T.SYSTEM, "prompt": T._prompt(a.title, segs), "run": run.id, "n": len(segs),
                        "article": a.id, "chars": sum(len(v) for v in segs.values()), "cut": cut, "body_sizes": sizes,
                        "model": (cfg.get("models") or {}).get("translate") or (cfg.get("models") or {}).get("write")}
print("@@" + json.dumps(out, ensure_ascii=False))
'''

JUDGE = COMMON + r'''
stage, text, meta = sys.argv[1], open(sys.argv[2], encoding="utf-8").read(), json.load(open(sys.argv[3], encoding="utf-8"))
HG = lambda t: any("가" <= c <= "힣" for c in t)
def look(texts):
    texts = [str(t) for t in texts]
    return {"글 수": len(texts), "빈 글": sum(1 for t in texts if not t.strip()), "한글 없는 글": sum(1 for t in texts if t.strip() and not HG(t)),
            "깨진 글자": sum(t.count("�") for t in texts), "가나": sum(1 for t in texts if re.search("[぀-ヿ]", t)),
            "한자": sum(1 for t in texts if re.search("[一-鿿]", t)), "글자 수": sum(len(t) for t in texts)}
try:
    ans = parse_json_answer(text)
except AiError as e:
    print("@@" + json.dumps({"통과": False, "까닭": str(e)[:300]}, ensure_ascii=False)); sys.exit(0)
try:
    json.loads(text.strip()); how = "그대로"
except ValueError:
    how = "울타리·앞뒤 말을 떼고"
res = {"JSON": how}
want_prompt = json.loads(meta["prompt"])
with db.open() as s, s.no_autoflush:
    run = s.get(NewsRun, meta["run"])
    ai = Fake(ans)
    if stage == "rank":
        p = P.Pipeline(db, cfg, None, ai, now=run.started_at)  # 글에 실린 이슈 그대로(그 뒤 회차가 DB를 바꿔도 판정이 안 흔들리게)
        ranked = p.rank(s, [(s.get(NewsIssue, x["id"]), x["score"]) for x in want_prompt["items"]])
        rows = [r for r in P._unwrap(ans, "ranking") if isinstance(r, dict)]
        ids = [P._int(r.get("id")) for r in rows]
        want = {i["id"] for i in want_prompt["items"]}
        imp = [r.get("impact") for r in rows]
        ref = {i.issue_id: i.score for i in s.scalars(select(NewsRunItem).where(NewsRunItem.run_id == run.id))}
        both = [i.id for i, _ in ranked if i.id in ref]
        top = lambda f, n: set(sorted(both, key=f)[:n])
        mine = {i.id: v for i, v in ranked}
        res.update({"통과": bool(rows) and not (want - set(ids)), "후보": len(want), "매긴 수": len(rows), "빠진 후보": len(want - set(ids)), "모르는 id": len(set(ids) - want),
                    "겹친 id": len(ids) - len(set(ids)), "점수 범위 밖": sum(1 for v in imp if not isinstance(v, (int, float)) or not 1 <= v <= 100),
                    "점수 최소·최대": [min(imp), max(imp)] if imp and all(isinstance(v, (int, float)) for v in imp) else imp[:3],
                    "서로 다른 점수 수": len(set(map(str, imp))), "같은 사건으로 합침": p.stats["merged_same_event"], "남은 카드": len(ranked),
                    "Claude와 위 10개 겹침": len(top(lambda i: -mine[i], 10) & top(lambda i: -ref[i], 10)), "견준 카드": len(both)})
    elif stage == "write":
        p = P.Pipeline(db, cfg, None, ai, now=run.started_at)
        ids = {i["id"] for i in want_prompt["issues"]}
        need = [(s.get(NewsIssue, i), 0.0) for i in ids]
        for i, _ in need:
            i.text_version = i.version - 1
        p.write(s, need)
        cards = [c for c in P._unwrap(ans, "cards") if isinstance(c, dict)]
        texts = [str(c.get(k) or "") for c in cards for k in ("title", "summary", "why")] + [str(q) for c in cards for q in (c.get("questions") or [])]
        res.update({"통과": p.stats["written"] == len(ids), "이슈": len(ids), "쓴 카드": p.stats["written"], "카드 줄": len(cards),
                    "제목 40자 넘음": sum(1 for c in cards if len(str(c.get("title") or "")) > 40), "why 40자 넘음": sum(1 for c in cards if len(str(c.get("why") or "")) > 40),
                    "why 해요체 아님": sum(1 for c in cards if not re.search(r"요[.!]?$", str(c.get("why") or "").strip())),
                    "질문 2~3개 아님": sum(1 for c in cards if not isinstance(c.get("questions"), list) or not 2 <= len(c["questions"]) <= 3),
                    "update인데 changed 빔": sum(1 for c in cards if next((w["kind"] for w in want_prompt["issues"] if w["id"] == P._int(c.get("id"))), "") == "update" and not c.get("changed")),
                    "본문 글": look(texts)})
    else:
        a = s.get(NewsArticle, meta["article"])
        try:
            html = T.translate_one(ai, meta["model"], a, None)
            got = ans.get("segments") if isinstance(ans, dict) else None
            got = {str(i): v for i, v in enumerate(got, 1)} if isinstance(got, list) else (got or {})
            segs = want_prompt["segments"]
            miss = [n for n in segs if not str(got.get(n) or "").strip()]
            res.update({"통과": True, "조각": len(segs), "빠진 조각": len(miss), "번호 없는 조각": len([n for n in got if n not in segs]), "HTML 글자": len(html),
                        "제목": str(ans.get("title") or ""), "원문 글자": sum(len(v) for v in segs.values()), "번역 글": look([got.get(n) or "" for n in segs]),
                        "원문 그대로인 조각": sum(1 for n in segs if str(got.get(n) or "").strip() == segs[n].strip())})
        except AiError as e:
            res.update({"통과": False, "까닭": str(e)})
    s.rollback()
print("@@" + json.dumps(res, ensure_ascii=False))
'''


def py(code, *args, timeout=180):
    import dvops_newsai as A
    uv = next((p for p in ("/opt/homebrew/bin/uv", f"{A.USER}/.local/bin/uv") if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--no-sync", "--project", f"{A.APP}/server", "python", "-c", code, *args], cwd=f"{A.APP}/server",
                       capture_output=True, text=True, timeout=timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    return r.returncode, r.stdout, r.stderr


def picked(out):
    ln = next((x for x in out.splitlines() if x.startswith("@@")), None)
    return json.loads(ln[2:]) if ln else None


def prompts():
    import dvops_newsai as A
    code, out, err = py(PROMPTS)
    d = picked(out)
    if code or d is None:
        print((out + err)[-2500:])
        return 1
    os.makedirs(A.OUT, exist_ok=True)
    for stage, m in d.items():
        with open(f"{A.OUT}/stage-{stage}.json", "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False)
        print(stage, {k: v for k, v in m.items() if k not in ("prompt", "system")}, f"{len(m['prompt'])}자 {len(m['prompt'].encode())}바이트")
    return 0


def judge(stage, label):
    import dvops_newsai as A
    base = f"{A.OUT}/st-{stage}-{label}"
    text = A.read(LABELS[label][0], open(f"{base}.out", encoding="utf-8").read())[0]
    if not text:
        return None
    with open(f"{base}.answer", "w", encoding="utf-8") as f:
        f.write(text)
    code, out, err = py(JUDGE, stage, f"{base}.answer", f"{A.OUT}/stage-{stage}.json")
    return picked(out) or {"판정 오류": (out + err)[-600:]}


def tool_names(line):
    """흘러나오는 한 줄에서 부른 도구 이름(codex item, grok tool_use, kimi tool_calls)."""
    try:
        m = json.loads(line)
    except ValueError:
        return []
    if not isinstance(m, dict):
        return []
    it = m.get("item") or {}
    out = [str(it.get("type"))] if it.get("type") not in (None, "agent_message", "reasoning", "error") else []
    content = (m.get("message") or {}).get("content") if isinstance(m.get("message"), dict) else None
    out += [str(c.get("name")) for c in content or [] if isinstance(c, dict) and c.get("type") == "tool_use"]
    return out + [str((c.get("function") or {}).get("name")) for c in m.get("tool_calls") or [] if isinstance(c, dict)]


def call(stage, label):
    import dvops_newsai as A
    cli, effort = LABELS[label]
    d = json.load(open(f"{A.OUT}/stage-{stage}.json", encoding="utf-8"))
    base = f"{A.OUT}/st-{stage}-{label}"
    with tempfile.TemporaryDirectory(prefix="newsai-") as tmp:
        cwd = f"{tmp}/cwd"
        os.makedirs(cwd)
        argv, stdin, extra = A.build(cli, cwd, tmp, d["system"], d["prompt"], None, effort)
        why, lines, errs, tools = None, [], [], []
        t0 = time.monotonic()
        p = subprocess.Popen(argv, cwd=cwd, env={**A.env(), **extra}, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL, start_new_session=True)

        def kill():
            try:
                os.killpg(p.pid, signal.SIGKILL)  # 새 세션으로 띄운 내 자식 묶음만
            except ProcessLookupError:
                pass

        def late():
            nonlocal why
            why = why or f"시간 초과 {LIMIT}초"
            kill()

        timer = threading.Timer(LIMIT, late)
        timer.start()
        drain = threading.Thread(target=lambda: errs.append(p.stderr.read()), daemon=True)
        drain.start()
        if stdin is not None:
            def feed():
                try:
                    p.stdin.write(stdin.encode())
                    p.stdin.close()
                except OSError:
                    pass
            threading.Thread(target=feed, daemon=True).start()
        for raw in p.stdout:
            ln = raw.decode(errors="replace")
            lines.append(ln)
            got = tool_names(ln)
            tools += got
            if any(SHELL.search(x) for x in got):
                why = f"셸을 불러 끊음: {got}"
                kill()
                break
        code = p.wait()
        timer.cancel()
        sec = round(time.monotonic() - t0, 1)
        drain.join(5)
        left = sorted(os.listdir(cwd))
    out, err = "".join(lines), b"".join(errs).decode(errors="replace")
    for ext, t in (("out", out), ("err", err)):
        with open(f"{base}.{ext}", "w", encoding="utf-8") as f:
            f.write(t)
    text, tok, _, more = A.read(cli, out)
    v = {"stage": stage, "label": label, "exit": code, "cut": why, "seconds": sec, "prompt_bytes": len(d["prompt"].encode()), "answer_chars": len(text),
         "tokens": tok, "tools_called": tools, "cwd_files": left, **{k: more[k] for k in ("errors", "is_error", "subtype", "num_turns", "used_model", "used_effort", "init_tools") if k in more}}
    v["judge"] = None if why else judge(stage, label)
    if not text or code:
        v.update(stderr=err.strip()[-400:], stdout_tail=out.strip()[-400:])
    with open(f"{base}.json", "w", encoding="utf-8") as f:
        json.dump(v, f, ensure_ascii=False, indent=1)
    return v


def main(a):
    if a == ["retries"]:
        code, out, err = py(RETRIES)
        print(out + (err[-2500:] if code else ""))
        return code
    if a == ["stage-prompts"]:
        return prompts()
    if a[:1] == ["stage-judge"] and len(a) == 3 and a[2] in LABELS:
        print(json.dumps(judge(a[1], a[2]), ensure_ascii=False))
        return 0
    if a[:1] == ["stage"] and len(a) >= 3 and a[1] in ("rank", "write", "translate") and all(x in LABELS for x in a[2:]):
        with ThreadPoolExecutor(max_workers=5) as pool:
            for v in pool.map(lambda x: call(a[1], x), a[2:]):
                print(json.dumps(v, ensure_ascii=False))
        return 0
    print(__doc__)
    return 2
