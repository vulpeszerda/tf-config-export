"""롤플레이 턴 기록 보기(DV-5928): python3 tools/rp_peek.py <turns.jsonl> <턴 번호...>"""
import json
import sys

path, want = sys.argv[1], {int(x) for x in sys.argv[2:]}
for line in open(path):
    t = json.loads(line)
    if not want or t["turn"] in want:
        print(f"===== 턴 {t['turn']} seq {t['seq']} 답 {len(t['answer'])}자 pre={t.get('pre', '')[:80]!r}")
        print("USER:", t["user"][:300])
        print("ANSWER:\n" + t["answer"])
