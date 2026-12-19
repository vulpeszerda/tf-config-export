"""cc-live-bang <ID> <backend…> — LEADER-740(DV-820): 운영 엔진으로 진짜 세션에서 `!` 명령 확인.

backend마다: 시험 레포 → 세션(한 턴) → `! ls`(shell 이벤트·출력·종료 코드 0, turn_end 없음)
→ `! false`(출력 없음·종료 코드 1) → `! sleep 600` + 중지(stopped) → 보통 메시지로 ls 결과를 묻기(다음 턴 문맥에 들어갔나)
→ 세션·레포·worktree 정리. 0 모두 됨 · 1 하나라도 다름.
"""

import json
import os
import shutil
import time

import dvops as d

SECRET = "bangcheck-7f3a.txt"  # 레포에만 있는 파일 이름 — 에이전트가 ls 결과를 봐야만 답할 수 있다


def _events(sid):
    _, evs = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
    return evs if isinstance(evs, list) else []


def _wait_shell(sid, before, limit=60):
    """before 개수 뒤에 새 shell 이벤트가 생길 때까지."""
    end = time.time() + limit
    while time.time() < end:
        sh = [e for e in _events(sid) if e["kind"] == "shell"]
        if len(sh) > before:
            return sh[-1]["data"]
        time.sleep(1)
    raise RuntimeError("shell 이벤트가 안 옴(timeout)")


def one(tid, name):
    run_dir = f"{d.WORK}/cc-smoke/run-{tid}-bang-{name}"
    repo = f"{run_dir}/demo"
    tag = f"{tid.lower()}-bang-{name}-smoke"
    rid = sid = wt = None
    ok = True
    try:
        os.makedirs(repo)
        d.run("git", "init", "-q", "-b", "main", repo, check=True)
        for f in ("README.md", SECRET):
            with open(f"{repo}/{f}", "w") as fh:
                fh.write(f"# {tid}\n")
        d.run("git", "-C", repo, "add", ".", check=True)
        d.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = d._cc_req("POST", "/v1/repos", {"path": repo, "name": tag})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        body = {"repo_id": rid, "backend": name, "text": "안녕이라고만 답해. 도구는 쓰지 마."}
        if name == "claude":
            body["model"] = "haiku"
        code, s = d._cc_req("POST", "/v1/sessions", body)
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {s}")
        sid = s["session"]["id"]
        d._cc_wait_idle(sid, 180)

        ends0 = sum(e["kind"] == "turn_end" for e in _events(sid))
        d._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "! ls"})
        a = _wait_shell(sid, 0)
        d._cc_wait_idle(sid, 30)
        print(f"[{name}] ! ls → exit={a.get('exit_code')} status={a.get('status')} {a.get('duration_ms')}ms output={a.get('output', '')[:120]!r}")
        ok &= a.get("exit_code") == 0 and SECRET in a.get("output", "")

        d._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "!false"})
        b = _wait_shell(sid, 1)
        d._cc_wait_idle(sid, 30)
        print(f"[{name}] !false → exit={b.get('exit_code')} output={b.get('output')!r}")
        ok &= b.get("exit_code") == 1 and not b.get("output")

        d._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "! sleep 600"})
        time.sleep(2)
        _, info = d._cc_req("GET", f"/v1/sessions/{sid}")
        live = (info.get("live") or {}) if isinstance(info, dict) else {}
        print(f"[{name}] sleep 중 status={info['session']['status']} live_status={live.get('status')!r}")
        ok &= info["session"]["status"] == "running"
        d._cc_req("POST", f"/v1/sessions/{sid}/stop")
        c = _wait_shell(sid, 2, 30)
        d._cc_wait_idle(sid, 30)
        print(f"[{name}] 중지 → status={c.get('status')}")
        ok &= c.get("status") == "stopped"
        ends1 = sum(e["kind"] == "turn_end" for e in _events(sid))
        print(f"[{name}] ! 명령 세 개가 낸 turn_end {ends1 - ends0}개(0이어야)")
        ok &= ends1 == ends0

        d._cc_req("POST", f"/v1/sessions/{sid}/messages",
                  {"text": "방금 내가 ! ls로 본 결과에서 .txt로 끝나는 파일 이름만 그대로 답해. 도구는 쓰지 마."})
        info = d._cc_wait_idle(sid, 240)
        wt = info["session"].get("worktree_path")
        texts = [e["data"].get("text", "") for e in _events(sid) if e["kind"] == "text"]
        last = texts[-1] if texts else ""
        print(f"[{name}] 다음 턴 답: {last[:200]!r}")
        ok &= SECRET in last
        return ok
    except (RuntimeError, OSError, KeyError) as ex:
        print(f"[{name} `!` 시험 실패] {ex}")
        return False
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


def cc_live_bang(tid, names):
    res = {n: one(tid, n) for n in names}
    print(json.dumps(res))
    return 0 if all(res.values()) else 1
