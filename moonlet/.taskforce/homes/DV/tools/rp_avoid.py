"""롤플레이 디렉터 기록의 '피할 것' 보기(DV-5928): python3 tools/rp_avoid.py <directives.jsonl> [마지막 N]"""
import json
import sys

rows = [json.loads(x) for x in open(sys.argv[1]) if x.strip()]
n = int(sys.argv[2]) if len(sys.argv) > 2 else 10
for d in rows[-n:]:
    print(d["turn"], json.dumps(d.get("avoid"), ensure_ascii=False))
