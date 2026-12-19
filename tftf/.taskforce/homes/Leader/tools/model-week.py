"""usage-report 수요일 모델 추적: 지난 7일 turns>0 티켓을 모듈·종류별로 더한다(LEADER-1146·1267).
쓰는 법: python3 tools/model-week.py <since> <until> <work 폴더>
한 줄씩: 모듈 종류 · 실행 수 · 실행당 비용 · 실행당 턴 · 다시 깨어남(실행−티켓) · 실패. 원본은 <work 폴더>/week.json."""
import json
import os
import subprocess
import sys

since, until, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, "week.json")
with open(path, "w") as f:
    subprocess.run(["tf", "observe", "--usage", "--since", since, "--until", until, "--limit", "400"], stdout=f, check=True)
u = json.load(open(path))
agg = {}
for t in u["tickets"]:
    if not t.get("ticket") or not t.get("turns"):
        continue
    key = (t["ticket"].split(".")[-1].rsplit("-", 1)[0], t["kind"])
    a = agg.setdefault(key, {"tickets": 0, "runs": 0, "turns": 0, "cost": 0.0, "failed": 0})
    a["tickets"] += 1
    a["runs"] += t["runs"]
    a["turns"] += t["turns"]
    a["cost"] += t["cost_usd"]
    a["failed"] += t["failed_runs"]
print("tickets_listed", len(u["tickets"]), "total_cost", round(u["total"]["cost_usd"], 2))
for (m, k), a in sorted(agg.items(), key=lambda x: -x[1]["cost"]):
    r = a["runs"] or 1
    print(f"{m} {k} · {a['runs']}·${a['cost'] / r:.2f}·{a['turns'] / r:.1f}·{a['runs'] - a['tickets']}·{a['failed']} (합 ${a['cost']:.2f})")
