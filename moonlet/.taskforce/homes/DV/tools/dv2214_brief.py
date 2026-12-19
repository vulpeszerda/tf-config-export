"""DV-2214: spec JSON 한 경로의 짧은 요약 — 설명 첫 600자, 파라미터, 요청 본문·200 result 칸(이름: 타입 — 설명 첫 줄). 인자: json METHOD path [desc 길이]"""
import json
import sys

spec = json.load(open(sys.argv[1], encoding="utf-8"))
method, path = sys.argv[2].lower(), sys.argv[3]
dlen = int(sys.argv[4]) if len(sys.argv) > 4 else 600


def deref(x):
    seen = 0
    while isinstance(x, dict) and "$ref" in x and seen < 10:
        node = spec
        for k in x["$ref"].lstrip("#/").split("/"):
            node = node[k]
        x, seen = node, seen + 1
    return x


def props(x, pre="", d=0):
    x = deref(x)
    if not isinstance(x, dict) or d > 4:
        return
    for part in x.get("allOf", []) + x.get("oneOf", []) + x.get("anyOf", []):
        props(part, pre, d + 1)
    if x.get("type") == "array" or "items" in x:
        props(x.get("items"), pre + "[]", d + 1)
    for k, v in (x.get("properties") or {}).items():
        v = deref(v)
        desc = (v.get("description") or "").strip().splitlines()
        enum = v.get("enum")
        print(f"  {pre}{k}: {v.get('type')}{' enum=' + str(enum) if enum else ''} — {desc[0][:110] if desc else ''}")
        if pre.count(".") < 3:
            props(v, pre + k + ".", d + 1)


op = spec["paths"][path][method]
print("##", method.upper(), path, op.get("summary"))
print((op.get("description") or "")[:dlen])
for p in op.get("parameters", []):
    p = deref(p)
    print(f"  param {p['name']}({p['in']}, req={p.get('required')}): {(p.get('description') or '')[:160]}")
body = (op.get("requestBody") or {}).get("content", {}).get("application/json", {}).get("schema")
if body:
    print(" body:")
    props(body)
ok = op.get("responses", {}).get("200", {}).get("content", {}).get("application/json", {}).get("schema")
if ok:
    print(" result:")
    props(ok)
