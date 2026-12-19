"""GPU 디스패처 멈춤 감시와 다시 켜기(DV-1839 → DV-1859, 집주인 상시 승인 UP-327 A — 디스패처 하나만).

`python3 bin/dvops.py media <하위 명령>`. 절차는 skills/gpu-dispatcher/SKILL.md.
  gpu-watch                        — 타이머 [gates]. 멈추면 1(그 실행의 DV 가 이어받는다)
  gpu-evidence <ID>                — 멈춤 증거를 파일로(다시 켜면 사라지는 것부터)
  gpu-restart <ID> --why "<이유>" [--other "<앞과 다른 이유인 근거>"] [--dry]
  gpu-handled <ID> "<결과>"        — 다시 켜지 않고 처리했다고 적는다
시험 인자: --data <dir> --conf <dir> --state <파일> --log <파일> --db <gpu.db> --ticket <ID>
"""
import json
import os
import sqlite3
import subprocess
import time

HOME = os.path.expanduser("~")
DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GPU_LABEL = "com.stella.media-gpu"
STALL = f"{DV}/work/media/gpu-stall"          # 증거 파일들과 다시 켠 기록(restarts.jsonl)
SELF_EXIT = "연달아 실패해 끝낸다"              # 디스패처가 스스로 끝날 때 남기는 로그 줄(launchd 가 다시 띄움)
WATCH_S = 300       # heartbeat 가 이보다 오래되면 멈춤(스스로 다시 뜨기 60초+launchd 10초보다 넉넉히)
TAKEOVER_S = 1800   # 처리하던 실행이 이만큼 지나도 처리 끝을 안 적으면 다음 감시가 이어받는다


def _opt(args, name, default):
    return args[args.index(name) + 1] if name in args else default


def _pid():
    p = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{GPU_LABEL}"], capture_output=True, text=True)
    return next((int(l.split("=")[1]) for l in p.stdout.splitlines() if l.strip().startswith("pid =")), None)


def _look(args):
    d = {"data": _opt(args, "--data", f"{HOME}/.local/share/media-gpu"),
         "conf": _opt(args, "--conf", f"{HOME}/.config/media-gpu"),
         "state": _opt(args, "--state", f"{DV}/work/media/gpu-watch.json"),
         "log": _opt(args, "--log", f"{HOME}/Library/Logs/media-gpu.log")}
    d["db"] = _opt(args, "--db", f"{d['data']}/gpu.db")
    d["st"] = json.load(open(d["state"])) if os.path.exists(d["state"]) else {}
    try:
        d["on"] = [x for x in open(f"{d['conf']}/enabled").read().split("\n") if x.strip() and not x.startswith("#")]
    except OSError:
        d["on"] = []
    try:
        d["hb"] = json.load(open(f"{d['data']}/dispatcher.json"))
        d["last"] = float(d["hb"]["alive_at"])
    except (OSError, ValueError, KeyError, TypeError):
        d["hb"], d["last"] = {}, None
    d["bad"] = bool(d["on"]) and (d["last"] is None or time.time() - d["last"] > WATCH_S)
    try:
        d["log_lines"] = open(d["log"], errors="replace").read().splitlines()
    except OSError:
        d["log_lines"] = []
    d["exits"] = sum(SELF_EXIT in l for l in d["log_lines"])
    d["when"] = time.strftime("%m-%d %H:%M:%S", time.localtime(d["last"])) if d["last"] else "기록 없음"
    return d


def _save(d, v):
    with open(d["state"], "w") as fh:
        json.dump(v, fh, ensure_ascii=False)


def _new_exits(d):
    return max(0, d["exits"] - d["st"].get("exits", d["exits"]))


def _restarts():
    try:
        return [json.loads(l) for l in open(f"{STALL}/restarts.jsonl") if l.strip()]
    except OSError:
        return []


def watch(args):
    """heartbeat 파일만 본다(gpu.db·디스패처에 기대지 않는다). 집주인 멈춤·풀림 알림은 Moonlet 서버 gpu_watch.py 몫(DV-1843).
    0 정상 · 다른 실행이 처리 중 · 이미 처리함 / 1 이 실행이 이어받는다(Leader 를 거치지 않는다)."""
    d, now = _look(args), time.time()
    st, me = d["st"], _opt(args, "--ticket", os.environ.get("TF_TICKET_ID", ""))
    print(f"스위치 {d['on']} · heartbeat {d['when']}" + (f"({now - d['last']:.0f}초 전)" if d["last"] else "")
          + f" → {'멈춤' if d['bad'] else '정상'}")
    if not d["bad"]:
        if st.get("ticket"):
            print(f"풀림: {st['ticket']}이 맡은 멈춤({st.get('when')})이 끝났다 — 처리: {st.get('handled') or '적힌 것 없음'}")
        _save(d, {"exits": d["exits"]})
        return 0
    if st.get("ticket") and st.get("handled"):
        print(f"이미 처리함: {st['ticket']} — {st['handled']}")
        return 0
    if st.get("ticket") and st["ticket"] != me and now - st["at"] < TAKEOVER_S:
        print(f"{st['ticket']}이 처리 중({(now - st['at']) / 60:.0f}분째)")
        return 0
    _save(d, {"exits": st.get("exits", d["exits"]), "ticket": me or "?", "at": now, "when": d["when"]})
    print("할 일: skills/gpu-dispatcher/SKILL.md 대로 이 실행이 처리한다(UP-327 A: 증거를 남기고 다시 켠다).")
    return 1


def evidence(args):
    """무엇 하나가 실패해도 나머지는 남긴다. 판단에 쓸 값은 화면에도 찍는다."""
    tid, d = args[0], _look(args)
    os.makedirs(STALL, exist_ok=True)
    out = f"{STALL}/{time.strftime('%m%d-%H%M%S')}-{tid.split('.')[-1]}.txt"
    pid = _pid()
    kids = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split() if pid else []
    who = [str(pid), *kids] if pid else []

    def sh(name, *cmd, tail=None):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=60)
            t = p.stdout + p.stderr
        except (OSError, subprocess.SubprocessError) as ex:
            t = f"{type(ex).__name__}: {ex}"
        with open(out, "a") as f:
            f.write(f"\n===== {name} =====\n" + ("\n".join(t.splitlines()[-tail:]) if tail else t) + "\n")

    with open(out, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {tid} · launchd pid {pid} · heartbeat {d['when']} {d['hb']} · 스위치 {d['on']}\n")
    if pid:
        sh("스택 5초(sample)", "sample", str(pid), "5", "-mayDie", "-file", out.replace(".txt", "-stack.txt"))
    for p in who:
        sh(f"열린 파일 pid {p}", "lsof", "-n", "-P", "-p", p)
    if who:
        sh("프로세스", "ps", "-o", "pid=,ppid=,pgid=,stat=,lstart=,time=,args=", "-p", ",".join(who))
    sh("launchd", "launchctl", "print", f"gui/{os.getuid()}/{GPU_LABEL}", tail=60)
    sh("도는 작업·표(gpu.db)", "sqlite3", "-readonly", d["db"],
       "SELECT 'lease',* FROM leases; SELECT 'ticket',* FROM tickets WHERE status IN ('queued','running');")
    sh("디스패처 로그 끝", "tail", "-n", "300", d["log"])
    sh("agents.log 끝", "tail", "-n", "80", f"{d['data']}/agents.log")
    sh("run-job.log 끝", "tail", "-n", "80", f"{d['data']}/run-job.log")
    sh("맥 상태", "sh", "-c", "uptime; vm_stat | head -8; df -h / | tail -1; launchctl limit maxfiles")
    print(f"증거: {out} ({os.path.getsize(out)} B)")
    if pid:
        r = subprocess.run(["lsof", "-n", "-P", "-p", str(pid)], capture_output=True, text=True).stdout.splitlines()[1:]
        print(f"디스패처 열린 fd {sum(1 for l in r if len(l.split()) > 3 and l.split()[3][:1].isdigit())}개")
    log = d["log_lines"][-200:]
    fails = [l for l in log if "한 바퀴 실패" in l]
    print(f"로그 끝 200줄 중 실패 {len(fails)}줄 · 마지막: {fails[-1][:200] if fails else '없음'}")
    print("로그 마지막 5줄:\n" + "\n".join("  " + l[:200] for l in log[-5:]))
    print(f"스스로 꺼져 launchd 가 다시 띄운 수(마지막 정상 뒤): {_new_exits(d)}")
    print("앞서 다시 켠 기록:\n" + ("\n".join("  " + json.dumps(x, ensure_ascii=False) for x in _restarts()[-5:]) or "  없음"))
    if not d["bad"]:
        print("주의: 지금은 멈춤이 아니다(heartbeat 정상 또는 스위치 꺼짐)")
    d["st"]["evidence"] = out
    _save(d, d["st"])
    return 0


def _leases(d):
    """살아 있는 run-job [(표, pid, 프로세스 그룹)]. 못 읽으면 None."""
    try:
        c = sqlite3.connect(f"file:{d['db']}?mode=ro", uri=True, timeout=10)
        rows = c.execute("SELECT ticket, pid FROM leases").fetchall()
        c.close()
    except sqlite3.Error as ex:
        print(f"gpu.db 를 못 읽음: {ex}")
        return None
    out = []
    for t, p in rows:
        try:
            out.append((t, p, os.getpgid(p)))
        except OSError:
            pass   # 이미 끝난 run-job — 새 디스패처가 거둔다
    return out


def _job_ok(d, ticket, pid):
    """다시 켠 뒤 그 run-job 이 살아 있거나 그사이 제대로 끝났나."""
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        pass
    try:
        c = sqlite3.connect(f"file:{d['db']}?mode=ro", uri=True, timeout=10)
        r = c.execute("SELECT status FROM tickets WHERE id=?", (ticket,)).fetchone()
        c.close()
    except sqlite3.Error:
        return False
    return bool(r) and r[0] in ("done", "canceled")


def restart(args):
    """하나라도 어긋나면 켜지 않는다(1): 지금도 멈춤 · 이 멈춤의 증거 있음 · 같은 이유로 켠 적 없음 · 도는 run-job 이 따로 선 세션.
    --why 가 앞 기록과 같거나, 마지막 정상 뒤 스스로 꺼졌다 launchd 가 띄운 적이 있으면 같은 이유로 본다.
    run-job 이 디스패처가 죽어도 사는 것: spawn 의 start_new_session, plist 의 AbandonProcessGroup,
    media-kit tests/test_gpu.py test_dispatcher_restart_keeps_running_job."""
    tid, why, other = args[0], _opt(args, "--why", ""), _opt(args, "--other", "")
    d = _look(args)
    st = d["st"]
    if not why:
        print('--why "<짧은 이유>"가 없다')
        return 2
    if not d["bad"]:
        print(f"멈춤이 아니다(heartbeat {d['when']}) — 켜지 않는다")
        return 1
    ev = st.get("evidence")
    if not ev or not os.path.exists(ev) or os.path.getmtime(ev) < st.get("at", 0):
        print("이 멈춤의 증거가 없다 — 먼저 gpu-evidence")
        return 1
    same = [x for x in _restarts() if x["why"] == why]
    if (_new_exits(d) or same) and not other:
        print(f"같은 이유로 이미 다시 켰다(스스로 꺼졌다 켜짐 {_new_exits(d)}번, 같은 --why 기록 {len(same)}건) — 켜지 않고 원인을 조사한다")
        return 1
    jobs = _leases(d)
    if jobs is None:
        print("도는 작업을 확인하지 못해 켜지 않는다 → Leader decision")
        return 1
    old = _pid()
    try:
        grp = os.getpgid(old) if old else None
    except OSError:
        grp = None
    tied = [j for j in jobs if j[2] == grp]
    print(f"도는 run-job {[(t, p) for t, p, _ in jobs]}" + (f" · 디스패처와 같은 그룹 {tied}" if tied else ""))
    if tied:
        print("다시 켜면 끊길 작업이 있어 켜지 않는다 → Leader decision")
        return 1
    if "--dry" in args:
        print(f"켤 것: launchctl kickstart -k gui/{os.getuid()}/{GPU_LABEL} (dry — 켜지 않음)")
        return 0
    t0 = time.time()
    p = subprocess.run(["launchctl", "kickstart", "-k", f"gui/{os.getuid()}/{GPU_LABEL}"], capture_output=True, text=True)
    print(f"kickstart rc={p.returncode} {p.stderr.strip()}")
    beats = []
    while len(beats) < 2 and time.time() - t0 < 100:
        time.sleep(10)
        h = _look(args)
        if h["last"] and h["last"] > t0 and h["hb"].get("pid") != old and (not beats or h["last"] > beats[-1]):
            beats.append(h["last"])
    lost = [(t, q) for t, q, _ in jobs if not _job_ok(d, t, q)]
    ok = p.returncode == 0 and len(beats) == 2 and not lost
    print(f"pid {old} → {_pid()} · 새 heartbeat {len(beats)}/2번 · 끊긴 run-job {lost}")
    with open(f"{STALL}/restarts.jsonl", "a") as f:
        f.write(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "ticket": tid, "why": why, "other": other,
                            "stalled_since": d["when"], "pid": [old, _pid()], "jobs": len(jobs), "ok": ok,
                            "evidence": ev}, ensure_ascii=False) + "\n")
    st["handled"] = f"다시 켬({'정상' if ok else '확인 실패'}) — {why}"
    _save(d, st)
    return 0 if ok else 1


def handled(args):
    d = _look(args)
    if not d["st"].get("ticket"):
        print("맡은 멈춤이 없다")
        return 1
    d["st"]["handled"] = f"{args[0]}: {args[1]}"
    _save(d, d["st"])
    print(d["st"])
    return 0


COMMANDS = {"gpu-watch": watch, "gpu-evidence": evidence, "gpu-restart": restart, "gpu-handled": handled}
