"""DV-2214: Chrome DOM으로 받은 토스 openapi.json(<pre> 안)을 JSON으로 꺼내 경로·요약을 찍는다. 인자: html [경로 접두어…]"""
import html
import json
import re
import sys

raw = open(sys.argv[1], encoding="utf-8").read()
m = re.search(r"<pre[^>]*>(.*)</pre>", raw, re.S)
text = html.unescape(m.group(1) if m else re.sub(r"<[^>]+>", "", raw))
spec = json.loads(text)
json.dump(spec, open(sys.argv[1].rsplit(".", 1)[0] + ".json", "w"), ensure_ascii=False, indent=1)
want = sys.argv[2:]
for path, ops in spec.get("paths", {}).items():
    for method, op in ops.items():
        if not isinstance(op, dict):
            continue
        if want and not any(w in path for w in want):
            continue
        print(method.upper(), path, "|", (op.get("summary") or "")[:80])
print("info:", json.dumps(spec.get("info"), ensure_ascii=False)[:600])
