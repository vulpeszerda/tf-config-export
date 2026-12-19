"""rp 실측 json의 턴마다 첫 줄·글자 수·도구를 보여 준다(DV-5508). 사용: python3 tools/rp_heads.py <label>.json [글자=90]"""
import json
import sys

rec = json.load(open(sys.argv[1]))
n = int(sys.argv[2]) if len(sys.argv) > 2 else 90
for t in rec["turns"]:
    first = (t["answer"].split("\n") or [""])[0]
    print(f"턴 {t['i']} | {t['chars']}자 | 입력: {t['user'][:40]!r} | 첫 줄: {first[:n]!r}")
