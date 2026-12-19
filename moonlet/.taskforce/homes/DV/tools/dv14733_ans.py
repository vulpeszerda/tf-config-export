"""DV-14733: 정체 구간(턴 a~b) 답 읽기 — 판정용, 보고엔 안 옮김."""
import json
import sys

d, lab, a, b = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
rec = json.load(open(f"{d}/{lab}.json"))
for t in rec["turns"]:
    if a <= t["i"] <= b:
        print(f"=== {lab} t{t['i']} 집주인: {t.get('user') or t.get('say') or ''}")
        print(t["answer"])
