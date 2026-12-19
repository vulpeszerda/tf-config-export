"""DV-5928: 실제 롤플레이 답 전부에 rp_clean.strip_meta를 돌려 바뀐 답만 보인다(읽기만).
python3 tools/rp_clean_check.py <server 폴더> <turns.jsonl...>"""
import json
import sys

sys.path.insert(0, sys.argv[1])
from moonlet_server.ccengine.rp_clean import strip_meta  # noqa: E402

total = changed = 0
for path in sys.argv[2:]:
    for line in open(path):
        if not line.strip():
            continue
        t = json.loads(line)
        total += 1
        out, cut = strip_meta(t["answer"])
        if cut:
            changed += 1
            print(f"== {path.split('/plays/')[-1]} 턴 {t['turn']}: {len(t['answer'])}자 → {len(out)}자")
            print("남김 앞:", out[:120].replace("\n", " "))
            print("남김 끝:", out[-120:].replace("\n", " "))
print(f"답 {total}개 중 바뀐 답 {changed}개")
