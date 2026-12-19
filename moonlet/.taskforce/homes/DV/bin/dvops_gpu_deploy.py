"""DV-2233(AR-59 9절): GPU 큐 편입 단계마다 되풀이하는 합치기 순서를 한 명령으로. `python3 bin/dvops.py media deploy …`

  deploy <ID> <태그> <브랜치> <레포...> [--line <스위치 줄>]
      레포: mk(media-kit) · sf(shorts-factory) · ig(image-gen). 순서:
      1. 도는 작업 0 확인(두 도구 active · leases · 계정 Pod) — 아니면 3(아무것도 안 함)
      2. media-gpu drain(새 작업 멈춤) → 레포마다 main 깨끗 확인 → main 에 <태그>(있으면 그대로) → merge --ff-only <브랜치>
      3. 디스패처 다시 띄우기(media-gpu install = bootout·bootstrap) → 새 pid 로 한 바퀴(heartbeat) 확인
      4. --line 이 있으면 ~/.config/media-gpu/enabled 에 그 줄을 덧붙임(있으면 그대로, 다른 줄은 안 건드림)
      5. media-gpu resume → status 한 줄
      0 됨 · 1 실패(어디서 멈췄는지 출력, 되돌리기: 레포 `git reset --hard <태그>` 는 사람 승인 범위 안에서 DV 가) · 3 도는 작업 있음
  undo-line <줄>    — 스위치에서 그 줄만 지움(되돌리기 1순위, AR-59 9절)
  wait-ticket <job> [초=540] — 표가 끝날 때까지(읽기 전용). 0 done · 1 failed/canceled/없음 · 20 아직
DV-2234(9절 2단계 Pod 문턱 확인):
  gate-live <ID>      — ① 돈 없이: 두 도구의 진짜 pod.sh up 을 가짜 장부(오늘 $9.99)로 → 종료 4·Pod 안 만듦(RunPod 주소는 막아 둠).
                        그다음 ③④ 실제(돈 씀, 약 $0.1, 승인 티켓만): shorts Pod 를 떨어진 프로세스로 — up 두 개 동시 → Pod 하나 ·
                        셋째 up → 터널 pid 그대로·ping · busy 없음 → down(--force 없이). 무엇이 실패해도 끝에 down.
                        결과 work/media/<ID>-gate.json. 0 시작함 · 1 ① 실패 · 2 승인 아님 · 3 도는 작업·Pod 있음
  gate-live-wait <ID> [초=540] — 위 결과가 끝날 때까지. 0 모두 됨 · 1 실패 있음 · 20 아직
"""
import json
import os
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
REPOS = {"mk": f"{HOME}/workspace/media-kit", "sf": f"{HOME}/workspace/shorts-factory",
         "ig": f"{HOME}/workspace/image-gen"}
SWITCH = f"{HOME}/.config/media-gpu/enabled"
HB = f"{HOME}/.local/share/media-gpu/dispatcher.json"


def _git(repo, *args):
    p = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True, timeout=60)
    return p.returncode, (p.stdout + p.stderr).strip()


def _hb():
    try:
        with open(HB) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _leases(gpu_run):
    import sqlite3

    c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True)
    try:
        return c.execute("SELECT COUNT(*) FROM leases").fetchone()[0], \
            c.execute("SELECT COUNT(*) FROM tickets WHERE status IN ('queued','running')").fetchone()[0]
    finally:
        c.close()


def deploy(args, active, gpu):
    line = None
    if "--line" in args:
        i = args.index("--line")
        line = args[i + 1]
        args = args[:i] + args[i + 2:]
    tid, tag, branch, *repos = args
    if not repos or any(r not in REPOS for r in repos):
        print(__doc__)
        return 2
    if active() != 0:
        print("[deploy] 도는 작업·Pod 가 있어 멈춤(아무것도 안 바꿈)")
        return 3
    leases, live = _leases(gpu)
    print(f"[deploy] {tid}: leases {leases} · 대기·도는 표 {live}")
    if leases or live:
        return 3
    if gpu(["drain", "--timeout", "600"]) != 0:
        print("[deploy] drain 이 안 끝남 — resume 하고 멈춤")
        gpu(["resume"])
        return 1
    for r in repos:
        repo = REPOS[r]
        rc, out = _git(repo, "status", "--porcelain")
        if rc or out:
            print(f"[deploy] {repo} main 이 깨끗하지 않음 — 멈춤(drain 유지):\n{out}")
            return 1
        rc, cur = _git(repo, "rev-parse", "--abbrev-ref", "HEAD")
        if cur != "main":
            print(f"[deploy] {repo} 가 main 이 아님({cur}) — 멈춤")
            return 1
        rc, _ = _git(repo, "rev-parse", "-q", "--verify", f"refs/tags/{tag}")
        if rc:
            rc, out = _git(repo, "tag", tag, "main")
            print(f"[deploy] {repo} 태그 {tag} → {_git(repo, 'rev-parse', '--short', 'main')[1]} rc={rc} {out}")
        rc, out = _git(repo, "merge", "--ff-only", branch)
        print(f"[deploy] {repo} merge --ff-only {branch} rc={rc} → main {_git(repo, 'rev-parse', '--short', 'main')[1]}")
        if rc:
            print(out)
            return 1
    old = _hb().get("pid")
    if gpu(["install"]) != 0:
        print("[deploy] 디스패처 다시 띄우기 실패")
        return 1
    end = time.time() + 90
    while time.time() < end:
        h = _hb()
        if h.get("pid") and h["pid"] != old and time.time() - float(h.get("alive_at", 0)) < 10:
            print(f"[deploy] 디스패처 새 pid {h['pid']}(전 {old}) 한 바퀴 돎")
            break
        time.sleep(2)
    else:
        print(f"[deploy] 새 디스패처가 90초 안에 한 바퀴를 못 돎(전 pid {old}, 지금 {_hb()}) — drain 유지")
        return 1
    if line:
        have = open(SWITCH).read().splitlines() if os.path.exists(SWITCH) else []
        if line not in [x.strip() for x in have]:
            with open(SWITCH, "a") as f:
                f.write(("" if not have or open(SWITCH).read().endswith("\n") else "\n") + line + "\n")
        print(f"[deploy] 스위치 {SWITCH}: {open(SWITCH).read().split()}")
    gpu(["resume"])
    return gpu(["status", "--json"])


def wait_ticket(args):
    """wait-ticket <job> [초=540] — gpu.db 표가 끝날 때까지 3초마다(읽기 전용). 0 done · 1 그 밖 끝 · 20 아직(같은 명령 다시)."""
    import sqlite3

    job, secs = args[0], float(args[1]) if len(args) > 1 else 540
    end = time.time() + secs
    while True:
        c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        try:
            r = c.execute("SELECT status, attempts, error, state FROM tickets WHERE job=? ORDER BY id DESC LIMIT 1",
                          (job,)).fetchone()
        finally:
            c.close()
        if r is None:
            print("표 없음")
            return 1
        if r["status"] in ("done", "failed", "canceled") or time.time() > end:
            print(json.dumps(dict(r), ensure_ascii=False))
            return 0 if r["status"] == "done" else (20 if r["status"] in ("queued", "running") else 1)
        time.sleep(3)


MK_PY = f"{HOME}/workspace/media-kit/.venv/bin/python"
DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POD_STATE = {"image-gen": f"{HOME}/.config/image-gen/pod.env", "shorts-factory": f"{HOME}/.config/shorts-factory/pod.env"}
SF_FWD = "8188:127.0.0.1:8188 -p"   # shorts 터널 ssh 의 명령줄(image-gen 은 8189:… 라 안 걸린다)


def _gate_file(tid):
    return f"{DV}/work/media/{tid}-gate.json"


def _gate_offline(env_fn):
    """① 두 도구의 진짜 pod.sh up — 가짜 장부(오늘 $9.99)·막힌 RunPod 주소로. Pod 를 만들 길이 없다."""
    import tempfile

    out = []
    for tool, args in (("image-gen", ["up"]), ("shorts-factory", ["up", "sfw", "--images-only"])):
        if os.path.exists(POD_STATE[tool]):
            out.append({"tool": tool, "ok": False, "why": "pod.env 가 있어 이 시험을 못 함"})
            continue
        d = tempfile.mkdtemp(prefix="dv2234-ledger-")
        env = env_fn(MEDIA_GPU_DATA=d, MEDIA_GPU_RUNPODCTL="/nonexistent/runpodctl",
                     MEDIA_GPU_GRAPHQL_URL="http://127.0.0.1:9/graphql")
        seed = ("import time;from media_kit import gpu;from media_kit.gpu.sched import day_start\n"
                "n=time.time();at=max(day_start(n)+1,n-3700)\n"
                "with gpu.db() as c: c.execute(\"INSERT INTO usage (at,backend,rate_usd_hour,part,seconds,usd,source) "
                "VALUES (?,'sls-ideogram',1.3,'run',1,9.99,'estimated')\",(at,))")
        s = subprocess.run([MK_PY, "-c", seed], env=env, capture_output=True, text=True, timeout=60)
        p = subprocess.run(["bash", f"{REPOS['ig' if tool == 'image-gen' else 'sf']}/scripts/pod.sh", *args], env=env,
                           capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
        text = (p.stdout + p.stderr)[-800:]
        ok = (s.returncode == 0 and p.returncode == 4 and "GPU 예산을 다 썼습니다" in text and "/h," not in text
              and not os.path.exists(POD_STATE[tool]))
        out.append({"tool": tool, "ok": ok, "rc": p.returncode, "out": text, "seed_rc": s.returncode})
        print(f"① {tool}: rc {p.returncode} {'됨' if ok else '실패'}\n{text.strip()}")
    return out


def _pgrep(pat):
    p = subprocess.run(["pgrep", "-f", pat], capture_output=True, text=True)
    return sorted(p.stdout.split())


def _rp_json(env, *args):
    p = subprocess.run([MK_PY, "-m", "media_kit.runpod", *args], env=env, capture_output=True, text=True, timeout=120)
    try:
        return p.returncode, json.loads(p.stdout)
    except ValueError:
        return p.returncode, p.stdout.strip()[-300:]


def gate_live(args, active, env_fn, may_write):
    tid = args[0]
    os.makedirs(f"{DV}/work/media", exist_ok=True)
    off = _gate_offline(env_fn)
    res = {"ticket": tid, "offline": off, "live": {}, "finished": False}
    with open(_gate_file(tid), "w") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    if not all(x["ok"] for x in off):
        return 1
    if not may_write():
        print("③④ 거절: Pod 를 켜는 시험은 승인 티켓(dvops_media.TOOL_WRITE)에서만")
        return 2
    if active() != 0:
        return 3
    p = subprocess.Popen(["python3", os.path.abspath(__file__), "_gate-child", tid], cwd=DV, env=env_fn(),
                         stdout=open(f"{DV}/work/media/{tid}-gate.log", "a"), stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    print(f"③④ 실제 시험을 떨어진 프로세스로 시작(pid {p.pid}). 기다리기: media gate-live-wait {tid}")
    return 0


def gate_child(tid):
    """떨어진 프로세스: shorts Pod 한 대로 ③④. 끝에 늘 down."""
    path = _gate_file(tid)
    with open(path) as f:
        res = json.load(f)
    live = res["live"]
    env = dict(os.environ)
    sh = f"{REPOS['sf']}/scripts/pod.sh"

    def save():
        with open(path, "w") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)

    def up():
        return subprocess.Popen(["bash", sh, "up", "sfw", "--images-only"], env=env, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True, stdin=subprocess.DEVNULL)

    t0 = time.time()
    try:
        ps = [up()]
        time.sleep(3)   # 첫 up 이 잠금을 쥔 뒤 둘째를 부른다(둘 다 Pod 없음을 볼 수 있는 자리)
        ps.append(up())
        outs = [p.communicate(timeout=1500)[0] for p in ps]
        live["two_ups"] = {"rc": [p.returncode for p in ps], "tail": [o[-600:] for o in outs],
                           "reuse": sum("기존 Pod 재사용" in o for o in outs), "seconds": round(time.time() - t0)}
        rc, pods = _rp_json(env, "pod-list")
        mine = [p for p in pods if str(p.get("name", "")).startswith("shorts-factory")] if isinstance(pods, list) else pods
        live["pods_after_two_ups"] = {"rc": rc, "shorts_pods": mine if not isinstance(mine, list) else len(mine),
                                      "cost_per_hr": [p.get("costPerHr") for p in mine] if isinstance(mine, list) else None}
        before = _pgrep(SF_FWD)
        save()
        p = up()
        o = p.communicate(timeout=900)[0]
        after = _pgrep(SF_FWD)
        ping = subprocess.run([f"{REPOS['sf']}/.venv/bin/comfy-remote", "ping"], env=env, capture_output=True, text=True,
                              timeout=60)
        live["third_up"] = {"rc": p.returncode, "kept": "터널이 살아 있어 그대로 둡니다" in o, "tail": o[-600:],
                            "forward_before": before, "forward_after": after, "ping_rc": ping.returncode}
        b = subprocess.run([MK_PY, "-m", "media_kit.runpod", "pod-busy", "--name", "shorts-factory"], env=env,
                           capture_output=True, text=True, timeout=60)
        live["pod_busy"] = {"rc": b.returncode, "out": b.stdout.strip()}
    except Exception as exc:  # noqa: BLE001
        live["error"] = repr(exc)
    finally:
        d = subprocess.run(["bash", sh, "down"], env=env, capture_output=True, text=True, timeout=300,
                           stdin=subprocess.DEVNULL)
        live["down"] = {"rc": d.returncode, "tail": (d.stdout + d.stderr)[-400:]}
        if os.path.exists(POD_STATE["shorts-factory"]):
            f2 = subprocess.run(["bash", sh, "down", "--force"], env=env, capture_output=True, text=True, timeout=300,
                                stdin=subprocess.DEVNULL)
            live["down_force"] = {"rc": f2.returncode, "tail": (f2.stdout + f2.stderr)[-400:]}
        rc, pods = _rp_json(env, "pod-list")
        live["account_pods_end"] = len(pods) if isinstance(pods, list) else pods
        live["seconds"] = round(time.time() - t0)
        res["finished"] = True
        save()


def _gate_ok(live):
    two, third = live.get("two_ups", {}), live.get("third_up", {})
    checks = {
        "③ up 두 개 → 둘 다 0·하나는 재사용·Pod 하나": two.get("rc") == [0, 0] and two.get("reuse") == 1
        and live.get("pods_after_two_ups", {}).get("shorts_pods") == 1,
        "④ 셋째 up → 터널 그대로·같은 pid·ping": third.get("rc") == 0 and third.get("kept")
        and third.get("forward_before") == third.get("forward_after") and len(third.get("forward_before") or []) == 1
        and third.get("ping_rc") == 0,
        "도는 작업 없음 → pod-busy 0 · down(--force 없이) 0": live.get("pod_busy", {}).get("rc") == 0
        and live.get("down", {}).get("rc") == 0,
        "끝에 계정 Pod 0": live.get("account_pods_end") == 0,
    }
    return checks


def gate_wait(args):
    tid, secs = args[0], float(args[1]) if len(args) > 1 else 540
    end = time.time() + secs
    while True:
        with open(_gate_file(tid)) as f:
            res = json.load(f)
        if res.get("finished") or time.time() > end:
            break
        time.sleep(5)
    if not res.get("finished"):
        print(f"아직 — {json.dumps(res['live'], ensure_ascii=False)[:400]}")
        return 20
    checks = _gate_ok(res["live"])
    for k, v in checks.items():
        print(f"{'됨' if v else '실패'} · {k}")
    print(json.dumps(res["live"], ensure_ascii=False, indent=1)[:3000])
    return 0 if all(checks.values()) else 1


def undo_line(args):
    line = args[0]
    have = open(SWITCH).read().splitlines()
    keep = [x for x in have if x.strip() != line]
    with open(SWITCH, "w") as f:
        f.write("\n".join(keep) + ("\n" if keep else ""))
    print(f"스위치: {keep}")
    return 0


if __name__ == "__main__" and sys.argv[1:2] == ["_gate-child"]:   # gate-live 가 띄우는 떨어진 프로세스
    gate_child(sys.argv[2])
