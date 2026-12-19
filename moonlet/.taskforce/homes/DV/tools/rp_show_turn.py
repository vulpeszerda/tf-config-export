"""DV-5950: rp 결과 json에서 턴 답을 문단 번호와 함께 찍는다.  python3 tools/rp_show_turn.py <json> <턴…>"""
import json
import sys

d = json.load(open(sys.argv[1]))
rows = d["turns"] if isinstance(d, dict) else d
for r in rows:
    if str(r["i"]) in sys.argv[2:]:
        text = r.get("answer") or r.get("before")
        print(f"=== 턴 {r['i']} 사용자: {r.get('user', '')}")
        for k, p in enumerate([p for p in text.split("\n\n") if p.strip()]):
            print(f"[{k}] {p}")
