"""cc-live-suggest <ID> — DV-1467(#895): 운영 엔진 진짜 claude 세션에서 입력어 추천이 실리는지 확인.

시험 레포 → 세 턴(기본 모델) → 턴마다 추천 글·답 끝..idle 시간 → 앱이 받는 대화 데이터(GET /api/cc/sessions/<id>, 배포 클론 코드)를
work/sug-<ID>/griffin/live.json에 저장(화면 그림용) → 그 추천 글을 앱의 보내기 길(op/send)로 보냄 → 그 글이 사용자 줄로 남고
보낸 뒤 앞 추천이 지워지는지 → 세션·레포·worktree 정리. 0 모두 됨 · 1 다름
"""
import os
import shutil
import subprocess
import time

import dvops as d
import dvops_promptsug as ps

VIEW_TAIL = """
    headers |= {{"X-Moonlet-UI": "39"}}
    r = c.get("/api/cc/sessions/{sid}?pages=1", headers=headers)
    open("{out}", "w").write(r.text)
    v = r.json()
    print("VIEW", r.status_code, "suggestion=", (v.get("composer") or {{}}).get("suggestion"))
    if {send}:
        s = c.post("/api/cc/sessions/{sid}/op/send", json={{"args": {{"text": v["composer"]["suggestion"], "cid": "dv1467-check"}}}}, headers=headers)
        print("SEND", s.status_code, s.text[:300])
"""


def _client(tid, sid, out, send):
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    base = f"{d.WORK}/sug-{tid}"
    db, nodes = f"{base}/check.db", f"{base}/no-nodes.toml"
    code = (d.SCREEN_PY.split("    me = c.get")[0] + VIEW_TAIL).format(db=db, nodes=nodes, sid=sid, out=out, send=send)
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{d.APP}/server", "python", "-c", code],
                       cwd=f"{d.APP}/server", capture_output=True, text=True, timeout=120)
    print(r.stdout.strip()[-1500:] if r.returncode == 0 else (r.stdout + r.stderr).strip()[-2500:])
    for f in (db, nodes):
        if os.path.exists(f):
            os.remove(f)
    return r.returncode


def _events(sid):
    _, evs = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=300")
    return evs if isinstance(evs, list) else []


def main(a):
    if len(a) != 1:
        print(__doc__)
        return 2
    tid = a[0]
    base = f"{d.WORK}/sug-{tid}"
    run_dir = f"{base}/run"
    repo, tag = f"{run_dir}/demo", f"{tid.lower()}-suggest-smoke"
    os.makedirs(f"{base}/griffin", exist_ok=True)
    rid = sid = wt = None
    ok = True
    try:
        os.makedirs(repo)
        d.run("git", "init", "-q", "-b", "main", repo, check=True)
        ps._seed(repo)
        d.run("git", "-C", repo, "add", ".", check=True)
        d.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = d._cc_req("POST", "/v1/repos", {"path": repo, "name": tag})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        got = 0
        texts = [ps.TURNS[0], ps.TURNS[1], "고마워. 지금까지 한 일을 한 줄로 정리해줘."]
        for i, text in enumerate(texts):
            if i == 0:
                code, s = d._cc_req("POST", "/v1/sessions", {"repo_id": rid, "text": text})
                if code != 200:
                    raise RuntimeError(f"세션 시작 실패 {code} {s}")
                sid = s["session"]["id"]
            else:
                d._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": text})
                time.sleep(1)
            info = d._cc_wait_idle(sid, 300)
            idle = time.time()
            ss = info["session"]
            wt = ss.get("worktree_path") or wt
            ends = [e for e in _events(sid) if e["kind"] == "turn_end"]
            late = round(idle - ends[-1]["at"], 2) if ends else None
            print(f"턴 {i + 1}: 추천={ss.get('suggestion')!r} · 답 끝 뒤 idle까지 약 {late}초 · 끝 {ends[-1]['data'].get('status') if ends else None}")
            got += bool(ss.get("suggestion"))
        print(f"추천 {got}/{len(texts)}")
        ok &= got == len(texts)
        last = d._cc_req("GET", f"/v1/sessions/{sid}")[1]["session"].get("suggestion")
        if not last:
            raise RuntimeError("마지막 턴에 추천이 없어 화면·보내기를 못 본다")
        ok &= _client(tid, sid, f"{base}/griffin/live.json", True) == 0
        time.sleep(1)
        now = d._cc_req("GET", f"/v1/sessions/{sid}")[1]["session"]
        print(f"보낸 직후 status={now['status']} 앞 추천={now.get('suggestion')!r}(None이어야)")
        ok &= now.get("suggestion") != last
        d._cc_wait_idle(sid, 300)
        users = [e for e in _events(sid) if e["kind"] in ("user", "user_text", "prompt")]
        print("사용자 줄:", [(e["kind"], (e["data"].get("text") or "")[:60]) for e in users])
        ok &= any((e["data"].get("text") or "").strip() == last for e in users)
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError) as ex:
        print(f"[추천 시험 실패] {ex}")
        return 1
    finally:
        if sid is not None:
            print("close", d._cc_req("POST", f"/v1/sessions/{sid}/close", {})[0])
        if rid is not None:
            print("delete_repo", d._cc_req("DELETE", f"/v1/repos/{rid}")[0])
        if sid is not None:
            print(d.cc_purge_session(sid))
        if wt and tag in wt:
            shutil.rmtree(wt, ignore_errors=True)
        shutil.rmtree(run_dir, ignore_errors=True)
