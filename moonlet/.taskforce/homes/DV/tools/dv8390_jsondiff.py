"""DV-8390: 두 스냅샷의 같은 화면 json을 숫자·요일을 지운 뒤 줄 단위로 견줘 다른 조각을 찍는다(조사용)."""
import difflib
import json
import re
import sys

M = re.compile(r"(?:(?:오늘|어제|그제|\d+/\d+|\d+월 \d+일)\s*)?\d+:\d+|오늘|어제|그제|\b[0-9a-f]{6,}\b|\d+|[월화수목금토일]요일|(?<=\()[월화수목금토일](?=\))")


def lines(p):
    return M.sub("0", json.dumps(json.load(open(p)), ensure_ascii=False, indent=1, sort_keys=True)).splitlines()


a, b = lines(sys.argv[1]), lines(sys.argv[2])
for l in list(difflib.unified_diff(a, b, n=0, lineterm=""))[:int(sys.argv[3]) if len(sys.argv) > 3 else 30]:
    print(l[:200])
