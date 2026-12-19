"""DV-2419: 토스 openapi.json에서 경로 목록(인자 없으면) 또는 고른 경로들의 파라미터·응답 스키마를 짧게 찍는다.
인자: json [경로 부분 문자열…] — 응답은 200 application/json 스키마를 $ref 풀어 속성 이름:형식(설명 앞 60자)로.
"""
import json
import sys

spec = json.load(open(sys.argv[1], encoding="utf-8"))
want = sys.argv[2:]


def deref(x):
    seen = 0
    while isinstance(x, dict) and "$ref" in x and seen < 20:
        node = spec
        for k in x["$ref"].lstrip("#/").split("/"):
            node = node[k]
        x = node
        seen += 1
    return x


def show(x, ind, depth):
    x = deref(x)
    if depth > 6 or not isinstance(x, dict):
        return
    for key in ("allOf", "oneOf", "anyOf"):
        for sub in x.get(key, []):
            show(sub, ind, depth + 1)
    if x.get("type") == "array" or "items" in x:
        show(x.get("items", {}), ind, depth + 1)
        return
    for name, p in (x.get("properties") or {}).items():
        p = deref(p)
        t = p.get("type") or ("obj" if p.get("properties") else "")
        if t == "array":
            it = deref(p.get("items", {}))
            t = "array<" + (it.get("type") or "obj") + ">"
        enum = f" enum={p['enum']}" if p.get("enum") else ""
        desc = (p.get("description") or "").replace("\n", " ")[:70]
        print(f"{ind}{name}: {t}{enum} — {desc}")
        if p.get("properties") or p.get("items") or p.get("allOf") or p.get("oneOf"):
            show(p, ind + "  ", depth + 1)


for path, ops in spec["paths"].items():
    for method, op in ops.items():
        if not isinstance(op, dict):
            continue
        if not want:
            print(method.upper(), path, "|", (op.get("summary") or "")[:70])
            continue
        if not any(w == path or (w.endswith("*") and path.startswith(w[:-1])) for w in want):
            continue
        print("=" * 4, method.upper(), path, "|", op.get("summary"))
        print("  desc:", (op.get("description") or "").replace("\n", " ")[:400])
        for prm in op.get("parameters", []):
            prm = deref(prm)
            sc = deref(prm.get("schema", {}))
            print(f"  P {prm.get('name')} ({prm.get('in')}{', req' if prm.get('required') else ''}) "
                  f"{sc.get('type', '')} {('enum=' + str(sc['enum'])) if sc.get('enum') else ''} "
                  f"default={sc.get('default')} max={sc.get('maximum')} — {(prm.get('description') or '').replace(chr(10), ' ')[:150]}")
        body = op.get("requestBody")
        if body:
            print("  BODY:")
            show(deref(body).get("content", {}).get("application/json", {}).get("schema", {}), "    ", 0)
        r = deref(op.get("responses", {}).get("200", {}))
        print("  RESP:")
        show(r.get("content", {}).get("application/json", {}).get("schema", {}), "    ", 0)
