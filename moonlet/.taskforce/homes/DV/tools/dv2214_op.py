"""DV-2214: 받은 spec JSON에서 한 경로(METHOD path)의 설명·파라미터·본문·응답 스키마를 $ref를 풀어(깊이 제한) 찍는다. 인자: json METHOD path [깊이]"""
import json
import sys

spec = json.load(open(sys.argv[1], encoding="utf-8"))
method, path = sys.argv[2].lower(), sys.argv[3]
depth = int(sys.argv[4]) if len(sys.argv) > 4 else 4


def res(x, d):
    if isinstance(x, dict):
        if "$ref" in x:
            if d <= 0:
                return x["$ref"]
            node = spec
            for k in x["$ref"].lstrip("#/").split("/"):
                node = node[k]
            return res(node, d - 1)
        return {k: res(v, d) for k, v in x.items() if k not in ("example", "examples")}
    if isinstance(x, list):
        return [res(v, d) for v in x]
    return x


op = spec["paths"][path][method]
print(json.dumps(res(op, depth), ensure_ascii=False, indent=1)[:int(sys.argv[5]) if len(sys.argv) > 5 else 12000])
