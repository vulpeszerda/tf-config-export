"""티켓 ID 목록(JSON 배열 파일)을 받아 한 줄 요약을 찍는다 — daily-report에서 DV 완료 티켓 훑기용.
쓰는 법: python3 tools/ticket-summary.py <ids.json> [건너뛸 kind,...]
"""
import json, subprocess, sys

ids = json.load(open(sys.argv[1]))
skip = set(sys.argv[2].split(",")) if len(sys.argv) > 2 else {"upgrade-check"}
for i in ids:
    t = json.loads(subprocess.run(["tf", "show", i], capture_output=True, text=True).stdout)
    if t["kind"] in skip:
        continue
    first = (t.get("result") or "").strip().splitlines()
    print(f'{i} [{t["kind"]}] {t["status"]} | {t["title"][:70]} || {first[0][:160] if first else ""}')
