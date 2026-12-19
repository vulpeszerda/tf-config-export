"""DV-1669: DV-1666 실제 응답 41개를 realcalc.normalize로 다듬어 표 수·행 수·열 표를 찍는다.
인자: <worktree server 폴더> <resp 폴더>"""
import json
import os
import sys

sys.path.insert(0, sys.argv[1])
from moonlet_server import realcalc  # noqa: E402
from moonlet_server.realcalc_spec import SPEC  # noqa: E402

bad = 0
for slug in SPEC:
    j = json.load(open(os.path.join(sys.argv[2], f"{slug}.json")))
    tables = realcalc.normalize(j)
    desc = []
    for t in tables:
        assert all(isinstance(r["value"], str) for r in t["rows"])
        desc.append(f"{t['title']}:{len(t['rows'])}행" if t["columns"] is None else f"{t['title']}:열{len(t['columns'])}x{len(t['cells'])}")
        strong = sum(r["strong"] for r in t["rows"])
        if strong:
            desc[-1] += f"(굵게{strong})"
    if not tables:
        bad += 1
    print(slug, " | ".join(desc) or "표 없음")
print("표 없음:", bad)
