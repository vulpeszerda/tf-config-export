"""DV-1669: spec.json 파라미터를 한 줄씩 — slug<TAB>name<TAB>type<TAB>req<TAB>sample<TAB>desc(잘라서).
인자: spec.json [폭] [number만=1]"""
import json
import sys

spec = json.load(open(sys.argv[1]))
width = int(sys.argv[2]) if len(sys.argv) > 2 else 110
only_num = len(sys.argv) > 3 and sys.argv[3] == "1"
for e in spec:
    if e["slug"] in ("account", "key"):
        continue
    s = e["sample"] or {}
    for p in e["params"]:
        if only_num and p["type"] != "number" and "[" not in p["name"]:
            continue
        sv = s.get(p["name"].split("[")[0], "")
        print(f"{e['slug']}\t{p['name']}\t{p['type']}\t{'Y' if p['required'] else ''}\t{json.dumps(sv, ensure_ascii=False)[:60]}\t{p['desc'][:width]}")
