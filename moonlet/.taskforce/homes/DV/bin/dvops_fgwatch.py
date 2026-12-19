"""fg-watch <초> [간격초] — DV-1665(LEADER-1030): 그 시간 동안 lsappinfo로 macOS Foreground 앱(Dock에 뜨고 앞으로 나올 수 있는 앱)을 몇 초마다 보고,
시작 때 없던 Foreground 앱이 생기면 이름·pid를 적는다. 같은 동안 떠 있던 java 계열(GradleWorkerMain·GradleDaemon·KotlinCompileDaemon 등)의 type도 적는다.
읽기 전용. 새 Foreground 앱이 없으면 0, 있으면 1.
"""
import re
import subprocess
import time


def _apps():
    """lsappinfo list → {pid: (name, type)}"""
    out = subprocess.run(["lsappinfo", "list"], capture_output=True, text=True, timeout=30).stdout
    apps = {}
    for block in re.split(r"\n(?=\s*\d+\) )", out):
        name = re.search(r'\d+\) "([^"]*)"', block)
        pid = re.search(r"pid\s*=\s*(\d+)", block)
        typ = re.search(r'type="([^"]*)"', block)
        if name and pid:
            apps[int(pid.group(1))] = (name.group(1), typ.group(1) if typ else "?")
    return apps


def _java_procs():
    """ps에서 java 프로세스의 pid → 메인 클래스 짐작(GradleWorkerMain 등)"""
    out = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True, timeout=30).stdout
    procs = {}
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if "/java" not in cmd.split(" ")[0]:
            continue
        m = re.search(r"(GradleWorkerMain|GradleDaemon|KotlinCompileDaemon|GradleMain|[\w.]+Main(Kt)?)\b", cmd)
        procs[int(pid)] = m.group(1) if m else "java"
    return procs


def main(a):
    secs = int(a[0]) if a else 300
    step = float(a[1]) if len(a) > 1 else 2
    base = {p for p, (_, t) in _apps().items() if t == "Foreground"}
    new_fg, java_seen = {}, {}
    end = time.time() + secs
    while time.time() < end:
        apps = _apps()
        for p, (n, t) in apps.items():
            if t == "Foreground" and p not in base and p not in new_fg:
                new_fg[p] = (n, time.strftime("%H:%M:%S"))
        for p, cls in _java_procs().items():
            n, t = apps.get(p, ("", "(lsappinfo에 없음)"))
            java_seen.setdefault(p, {"class": cls, "types": set()})["types"].add(t)
        time.sleep(step)
    print(f"감시 {secs}초 · 시작 때 Foreground {len(base)}개")
    print(f"java 프로세스 {len(java_seen)}개:")
    for p, v in sorted(java_seen.items()):
        print(f"  pid {p}\t{v['class']}\t{', '.join(sorted(v['types']))}")
    if new_fg:
        print(f"✘ 새 Foreground 앱 {len(new_fg)}개:")
        for p, (n, at) in new_fg.items():
            print(f"  pid {p}\t{n}\t{at}")
        return 1
    print("✔ 새 Foreground 앱 없음")
    return 0
