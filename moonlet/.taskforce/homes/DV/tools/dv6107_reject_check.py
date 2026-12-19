"""DV-6107: rp_refine.reject를 DV-5950 실측 전후 글(실제 grok 답·다듬은 글)에 돌려, 진짜 다듬은 글을 버리지 않는지 본다.
python3 tools/dv6107_reject_check.py <server 폴더> <결과 json…>"""
import json
import sys

sys.path.insert(0, sys.argv[1])
from moonlet_server.ccengine.rp_refine import reject  # noqa: E402

bad = 0
for f in sys.argv[2:]:
    for r in json.load(open(f)):
        why = reject(r["before"], r["after"])
        bad += bool(why)
        print(f"{f.split('/')[-1]} 답{r['i']}: {why or '씀'} (길이 {len(r['after']) / len(r['before']):.2f}배)")
print("버림", bad)
