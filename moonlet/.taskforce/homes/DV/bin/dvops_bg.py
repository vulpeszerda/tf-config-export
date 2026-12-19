"""DV-466(AR-35) 운영 엔진 실측. dvops.py가 부른다: `python3 bin/dvops.py cc-live-bg <ID>`.

진짜 claude 세션 한 턴: 백그라운드 Bash로 `sleep 900`을 띄우고 바로 답하게 한다 →
① 답 뒤 "답 끝 · 백그라운드 작업 1개 실행 중"이 되는지(live.answered·jobs) →
②' 답 끝에 보낸 메시지가 대기열이 아니라 그 claude로 바로 가 두 번째 답이 나오는지(PR-4) →
② 작업 줄 [멈추기](POST /v1/sessions/{sid}/jobs/{id}/stop)로 `stop_task`가 먹는지(알림 "멈췄어요") 아니면
   프로세스 끝내기로 갔는지("프로세스를 끝냈어요") → ③ `sleep 900`이 남았는지(pgrep). 시험 레포·세션은 지운다.
0 = 답 끝이 됐고 [멈추기]로 턴이 끝남 · 1 = 다름(출력이 근거).
"""

import os
import shutil
import time

import dvops as d

PROMPT = ("Bash 도구를 run_in_background=true로 써서 `sleep 900` 명령 하나만 백그라운드로 띄워라. "
          "결과를 기다리지 말고 바로 '띄웠다' 한 마디로 답을 끝내라. 다른 도구는 쓰지 마라.")


def _sleepers() -> str:
    return d.run("pgrep", "-fl", "sleep 900")[1].strip()


def cc_live_bg(tid: str) -> int:
    run_dir = f"{d.WORK}/cc-smoke/run-{tid}-bg"
    repo = f"{run_dir}/demo"
    rid = sid = None
    ok = False
    try:
        print(f"시작 전 sleep 900: {_sleepers()!r}")
        os.makedirs(repo)
        d.run("git", "init", "-q", "-b", "main", repo, check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write("# AR-35 시험 레포\n")
        d.run("git", "-C", repo, "add", ".", check=True)
        d.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
        code, r = d._cc_req("POST", "/v1/repos", {"path": repo, "name": f"ar35-bg-{tid}"})
        print(f"add_repo {code}")
        rid = r["id"]
        code, s = d._cc_req("POST", "/v1/sessions", {"repo_id": rid, "text": PROMPT, "model": "haiku"})
        print(f"create_session {code}")
        sid = s["session"]["id"]
        end, info = time.time() + 180, None
        while time.time() < end:
            _, info = d._cc_req("GET", f"/v1/sessions/{sid}")
            for ask in info["asks"]:  # Bash 승인 카드 → 허용
                choice = "allow" if ask["kind"] == "permission" else (ask["payload"].get("choices") or ["main"])[0]
                print(f"   ask {ask['kind']} {ask['payload'].get('summary')!r} -> {choice}")
                d._cc_req("POST", f"/v1/asks/{ask['id']}", {"choice": choice})
            live = info.get("live") or {}
            if live.get("answered") or info["session"]["status"] == "idle":
                break
            time.sleep(1)
        live = info.get("live") or {}
        print(f"① status={info['session']['status']} live.status={live.get('status')!r} jobs={live.get('jobs')}")
        print(f"   sleep 900: {_sleepers()!r}")
        if not live.get("answered") or not live.get("jobs"):
            print("답 끝 상태가 안 됨")
            return 1
        job = live["jobs"][0]
        # PR-4(AR-35 4.4): 답 끝에 보낸 메시지는 대기열이 아니라 살아 있는 claude로 → 작업이 남은 채 두 번째 답 끝
        t1 = time.time()
        code, out = d._cc_req("POST", f"/v1/sessions/{sid}/messages", {"text": "1+1은? 숫자 하나로만 답해라. 도구는 쓰지 마라."})
        print(f"②' 답 끝에 메시지 {code} {out}")
        end = time.time() + 90
        while time.time() < end:
            _, events = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
            ans = [e for e in events if e["kind"] == "answered"]
            if len(ans) >= 2:
                break
            time.sleep(1)
        _, info = d._cc_req("GET", f"/v1/sessions/{sid}")
        live = info.get("live") or {}
        print(f"   {time.time() - t1:.1f}초 뒤 답 끝 {len(ans)}번 · 둘째 답 {ans[-1]['data']['result'][:80]!r} · "
              f"live.status={live.get('status')!r} · 대기열 {info['session'].get('pending')}")
        if len(ans) < 2 or out.get("queued") is not False:
            print("답 끝 메시지가 바로 들어가지 않음")
        job = (live.get("jobs") or [job])[0]
        t0 = time.time()
        code, out = d._cc_req("POST", f"/v1/sessions/{sid}/jobs/{job['id']}/stop")
        print(f"② stop_job {code} {out}")
        end, shown = time.time() + 90, 0.0
        while time.time() < end:
            _, info = d._cc_req("GET", f"/v1/sessions/{sid}")
            if info["session"]["status"] == "idle":
                break
            if time.time() - shown >= 10:  # 안 끝나면 무엇이 남았는지(작업이 되살아났는지 등) 보이게
                shown, live = time.time(), info.get("live") or {}
                print(f"   +{time.time() - t0:.0f}초 live.status={live.get('status')!r} jobs={live.get('jobs')}")
            time.sleep(0.5)
        print(f"   {time.time() - t0:.1f}초 뒤 status={info['session']['status']}")
        _, events = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        for e in events:
            if e["kind"] in ("answered", "notice", "turn_end", "text"):
                print(f"   ev {e['kind']}: {str(e['data'].get('text') or e['data'].get('result') or e['data'].get('jobs'))[:200]}")
        killed = any("프로세스를 끝냈어요" in (e["data"].get("text") or "") for e in events if e["kind"] == "notice")
        stopped = any("멈췄어요" in (e["data"].get("text") or "") for e in events if e["kind"] == "notice")
        print(f"   stop_task 먹음={stopped} 프로세스 끝내기로 감={killed}")
        time.sleep(2)
        left = _sleepers()
        print(f"③ 끝난 뒤 sleep 900: {left!r}")
        ok = info["session"]["status"] == "idle" and len(ans) >= 2 and out.get("queued") is False
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError) as ex:
        print(f"[실측 실패] {ex!r}")
        return 1
    finally:
        if sid is not None:
            d._cc_req("POST", f"/v1/sessions/{sid}/stop")
            print(d.cc_purge_session(sid))
        if rid is not None:
            print(f"delete_repo {d._cc_req('DELETE', f'/v1/repos/{rid}')[0]}")
        shutil.rmtree(run_dir, ignore_errors=True)
