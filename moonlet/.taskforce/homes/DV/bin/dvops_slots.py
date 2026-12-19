"""DV-1860: 층 실행 자리 — 엔진이 띄운 실행 수와 tf await 수를 따로 센다(ps만 읽는다, 아무것도 띄우거나 끄지 않는다).

  slots now [표본 수] [간격 초]  — 지금 엔진 pid·시작 시각·실행 수·await 수(표본마다 한 줄). 기본 1번
  slots wait                     — waits(타이머 cond-watch)용. 3초 간격 10번 재고 work/t1860/samples.jsonl에 적는다.
                                   0 = await가 있을 때 (실행 + await)가 이어서 두 번 10을 넘음(옛 코드로는 안 되는 일) · 1 = 아직
  slots test                     — work/t1860/engine(엔진 클론)의 tests/test_await.py와 아래 EXTRA 시험을 설치본 코드로 돌린다(시험 폴더, 운영과 무관)
"""
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV = "/Users/stella/workspace/moonlet/.venv"
RUNNER = f"{VENV}/lib/python3.15/site-packages/taskforce/runner.py"
LOG = f"{DV}/work/t1860/samples.jsonl"
CAP = 10

EXTRA = '''
import os, sys, unittest
import test_await as ta
from helpers import module, script


class Full(ta.Base):
    """상한 3에서 await 5개를 맡기고 실행할 티켓 5개를 넣으면 실행 3 + await 3까지 뜬다(실행을 나중에 띄워도)."""
    def test_both_full(self):
        self.e.cfg["max_concurrency"] = 3
        for i in range(5):
            mid = f"M{i}"
            home = module(self.d, mid, ["ask"])[0]
            self.e.register(os.path.join(home, "module.toml"))
            script(home, "run", "#!/bin/sh\\nwhile [ ! -f go ]; do sleep 0.05; done\\n")
        for _ in range(5):
            self.e.await_("/A", self.doing(), ["sleep", "30"])
        self.r.dispatch()
        self.assertEqual(self.r._slots(), (0, 3))
        for i in range(5):
            self.e.send("/Leader", f"/M{i}", "ask", title="새 일", body="새 일")
        self.r.dispatch()
        print("상한 3 → (실행, await) =", self.r._slots(), "합", len(self.r.procs))
        self.assertEqual(self.r._slots(), (3, 3))


if __name__ == "__main__":
    import taskforce
    print("taskforce:", os.path.dirname(taskforce.__file__))
    unittest.main(verbosity=2)
'''


def procs():
    out = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,pgid=,stat=,lstart=,args="], capture_output=True, text=True,
                         env={**os.environ, "LC_ALL": "C"}).stdout
    ps = {}
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+(\d+)\s+(\S+)\s+(\w{3} \w{3} +\d+ [\d:]+ \d{4})\s+(.*)", line)
        if m:
            ps[int(m[1])] = {"ppid": int(m[2]), "pgid": int(m[3]), "stat": m[4],
                             "at": datetime.strptime(m[5], "%a %b %d %H:%M:%S %Y").timestamp(), "args": m[6]}
    return ps


def engine(ps):
    """이 실행의 조상 중 실행을 직접 띄운 엔진 — 조상 목록에서 설치본 taskforce로 도는 가장 위 프로세스."""
    pid, hit = os.getpid(), None
    while pid in ps and pid > 1:
        if VENV in ps[pid]["args"] and "agent_module" not in ps[pid]["args"]:
            hit = pid
        pid = ps[pid]["ppid"]
    return hit


def sample():
    ps = procs()
    e = engine(ps)
    if e is None:
        return None
    # 엔진은 실행·await를 새 세션으로 띄운다(pgid = pid). git·pip 같은 잠깐 도는 자식과 좀비는 뺀다
    kids = {p: v for p, v in ps.items() if v["ppid"] == e and v["pgid"] == p and "Z" not in v["stat"]}
    awaits = {p: v for p, v in kids.items() if is_await(v)}
    runs = {p: v for p, v in kids.items() if p not in awaits}
    old = min((v["at"] for v in kids.values()), default=None)
    # 엔진은 다시 뜰 때 execv라 pid·시작 시각이 그대로다. 자식이 모두 설치 뒤에 떴나는 '다시 떴을 수 있음'까지만 말해 준다
    return {"t": time.strftime("%m-%d %H:%M:%S"), "engine": e, "runs": len(runs), "awaits": len(awaits),
            "run_args": [short(v) for v in runs.values()], "await_args": [short(v) for v in awaits.values()],
            "after_install": old is not None and old > os.path.getmtime(RUNNER)}


def short(v):
    return f"{datetime.fromtimestamp(v['at']):%H:%M:%S} " + re.sub(r"^\S+/(?=\S+ )", "", v["args"])[:120]


def is_await(v):
    """await 명령은 DV가 맡긴 dvops·빌드 명령이다. 실행은 모듈 템플릿이거나 매니페스트의 스크립트(watch.py 등)다."""
    return "bin/dvops" in v["args"]


def show(s):
    print(f"{s['t']} 엔진 {s['engine']} 실행 {s['runs']} · await {s['awaits']} · 합 {s['runs'] + s['awaits']} · "
          f"도는 것이 모두 설치 뒤에 시작: {'예' if s['after_install'] else '아니오'}")


def main(a):
    if a[:1] == ["now"]:
        n, gap = int(a[1]) if len(a) > 1 else 1, float(a[2]) if len(a) > 2 else 3
        for i in range(n):
            s = sample()
            if s is None:
                print("엔진 프로세스를 못 찾음")
                return 2
            show(s)
            if i == 0 or s["runs"] + s["awaits"] > CAP:
                for x in s["run_args"]:
                    print("  실행", x)
                for x in s["await_args"]:
                    print("  await", x)
            if i < n - 1:
                time.sleep(gap)
        return 0
    if a == ["wait"]:
        ok = best = None
        hits = 0
        for i in range(10):
            s = sample()
            if s is None:
                print("엔진 프로세스를 못 찾음")
                return 2
            with open(LOG, "a") as f:
                f.write(json.dumps({k: s[k] for k in ("t", "engine", "runs", "awaits", "after_install")}) + "\n")
            hits = hits + 1 if s["awaits"] and s["runs"] + s["awaits"] > CAP else 0
            if hits >= 2:  # 옛 코드는 합이 10을 넘지 못한다
                ok = s
                break
            if best is None or (s["runs"], s["awaits"]) > (best["runs"], best["awaits"]):
                best = s
            if i < 9:
                time.sleep(3)
        show(ok or best)
        for x in (ok or {}).get("run_args", []):
            print("  실행", x)
        for x in (ok or {}).get("await_args", []):
            print("  await", x)
        return 0 if ok else 1
    if a[:1] == ["test"]:
        t = f"{DV}/work/t1860/engine/tests"
        with open(f"{t}/extra_slots.py", "w") as f:
            f.write(EXTRA)
        rc = 0
        for f in (a[1:] or ("test_await.py", "extra_slots.py")):
            code = (f"import sys; sys.path.insert(0, {t!r}); import taskforce, unittest, runpy; "
                    f"print('taskforce', taskforce.__file__); sys.argv=[{f!r}, '-v']; runpy.run_path({t + '/' + f!r}, run_name='__main__')")
            p = subprocess.run([f"{VENV}/bin/python", "-W", "ignore", "-c", code], cwd=f"{DV}/work/t1860", capture_output=True, text=True, timeout=400)
            print(f"== {f} 종료 {p.returncode}\n{(p.stdout + p.stderr)[-3500:]}")
            rc = rc or p.returncode
        return rc
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
