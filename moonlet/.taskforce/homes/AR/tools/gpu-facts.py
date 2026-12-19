"""AR-59: gpu.db(읽기 전용)와 쇼츠 project.json 실행 기록에서 실측 시간·돈을 뽑는다. 프롬프트는 읽지 않는다."""
import glob
import json
import os
import sqlite3
import sys
from datetime import datetime

H = os.path.expanduser("~")
db = f"{H}/.local/share/media-gpu/gpu.db"
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
c.row_factory = sqlite3.Row
print("python", sys.version.split()[0])
print("== tickets")
for r in c.execute("SELECT tool, model, track, kind, cls, backend, status, dummy, COUNT(*) n, SUM(images) imgs, MAX(images) mx, "
                   "ROUND(AVG(finished_at-started_at),1) sec FROM tickets GROUP BY tool, model, track, kind, cls, backend, status, dummy"):
    print(dict(r))
print("== usage")
for r in c.execute("SELECT backend, part, source, COUNT(*) n, ROUND(SUM(seconds)) s, ROUND(SUM(usd),4) usd, MIN(rate_usd_hour) r0, "
                   "MAX(rate_usd_hour) r1 FROM usage GROUP BY backend, part, source"):
    print(dict(r))
print("== pods")
for r in c.execute("SELECT backend, rate_usd_hour, ROUND(ended_at-started_at) sec FROM pods"):
    print(dict(r))
print("== days")
for r in c.execute("SELECT date(at,'unixepoch','localtime') d, ROUND(SUM(usd),4) usd FROM usage GROUP BY d"):
    print(dict(r))
print("== kv", [(r["k"], r["v"][:160]) for r in c.execute("SELECT k, v FROM kv")])
c.close()

print("== 쇼츠 단계 사이 초(앞 기록과의 차이)")
for f in sorted(glob.glob(f"{H}/Movies/shorts-factory/*/*/project.json")):
    hist = json.load(open(f)).get("history", [])
    prev, out = None, {}
    for h in hist:
        t = datetime.fromisoformat(h["at"])
        if prev and prev["step"] == h["step"] and h.get("backend") == "comfy" == prev.get("backend"):
            out.setdefault(h["step"], []).append(int((t - datetime.fromisoformat(prev["at"])).total_seconds()))
        prev = h
    print("/".join(f.split("/")[-3:-1]), {k: sorted(v) for k, v in out.items()},
          "fal" if any(h.get("backend") == "fal" for h in hist) else "fal 없음")
print("== _images 폴더 수", {t: len(glob.glob(f"{H}/Movies/shorts-factory/{t}/_images/*/")) for t in ("sfw", "nsfw")})
print("== enabled", open(f"{H}/.config/media-gpu/enabled").read().split())
