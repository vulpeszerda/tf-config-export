"""DV-5928: 전(옛 판 복제)·후(roleplay 레포) 롤플레이 실측을 나란히 돌리고 둘 다 끝나길 기다린다. 0 둘 다 0 · 1 아니면."""
import subprocess
import sys

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
runs = [
    ["python3", "bin/dvops.py", "rp", "live", "DV-5928", "work/dv5928-scn-before.json", "--repo", f"{HOME}/work/rp-before-DV-5928"],
    ["python3", "bin/dvops.py", "rp", "live", "DV-5928", "work/dv5928-scn-after.json"],
]
procs = [subprocess.Popen(r, cwd=HOME, stdout=open(f"{HOME}/work/dv5928-live-{i}.log", "w"), stderr=subprocess.STDOUT)
         for i, r in enumerate(runs)]
codes = [p.wait() for p in procs]
for i in range(len(runs)):
    print(f"--- run {i} exit {codes[i]}")
    print(open(f"{HOME}/work/dv5928-live-{i}.log").read()[-1500:])
sys.exit(0 if not any(codes) else 1)
