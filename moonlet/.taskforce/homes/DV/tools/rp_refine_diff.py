"""DV-5950: rp-refine 출력에서 바뀐 문단만 전/후로 찍고 usage를 보인다.  python3 tools/rp_refine_diff.py <출력 json>"""
import json
import sys

for r in json.load(open(sys.argv[1])):
    print(f"=== 턴 {r['i']} usage={json.dumps(r.get('usage'))[:300]} dur={r.get('duration_ms')}")
    b = [p for p in r["before"].split("\n\n") if p.strip()]
    a = [p for p in r["after"].split("\n\n") if p.strip()]
    for k, (x, y) in enumerate(zip(b, a)):
        if x.strip() != y.strip():
            print(f"[{k}] 전: {x}\n[{k}] 후: {y}\n")
