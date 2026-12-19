"""DV-1669: DV-1666 spec.json → Moonlet server/moonlet_server/realcalc_spec.py (41종 입력 칸 데이터).
인자: spec.json out.py
칸마다: name·label(설명 첫 마디)·type·required(조건 없는 필수만)·won(원 단위 → 서버가 ×10,000)·date(YYYYMMDD).
배열 칸: kind=items(물건[n][필드]) · list(값[n]) · list2(건물[n][] — 배열의 배열)."""
import json
import re
import sys

spec = [e for e in json.load(open(sys.argv[1])) if e["slug"] not in ("account", "key")]
WON = re.compile(r"(?<!만)원(/㎡)? 단위")
COND = re.compile(r"[A-Za-z_]+ ?= ?[A-Za-z]|일 때|중 하나|이면 필수")


def label(desc):
    return re.split(r"\. ", desc, maxsplit=1)[0].rstrip(".").strip()


def field(name, p):
    d = p["desc"]
    return {"name": name, "label": label(d), "type": p["type"],
            "required": bool(p["required"] and not COND.search(d)),
            "won": bool(WON.search(d)), "date": "YYYYMMDD" in d}


out = {}
for e in spec:
    params, groups = [], {}
    for p in e["params"]:
        n = p["name"]
        m = re.fullmatch(r"(\w+)\[n\]\[(\w+)\]", n)
        if m:
            g = groups.get(m.group(1))
            if g is None:
                g = groups[m.group(1)] = {"name": m.group(1), "label": "", "type": "array", "required": False,
                                          "won": False, "date": False, "kind": "items", "fields": []}
                params.append(g)
            f = field(m.group(2), p)
            g["fields"].append(f)
            g["required"] = g["required"] or f["required"]
            continue
        m = re.fullmatch(r"(\w+)\[n\](\[\])?", n)
        if m:
            f = field(m.group(1), p)
            f["kind"] = "list2" if m.group(2) else "list"
            params.append(f)
            continue
        assert re.fullmatch(r"\w+", n), (e["slug"], n)
        params.append(field(n, p))
    out[e["slug"]] = {"title": e["title"], "params": params}

L = ['"""부동산계산기 API(calcapi.fran.kr/v1) 41종 입력 칸 — 생성 파일, 손으로 고치지 않는다.',
     "",
     "DV-1666이 받은 공식 문서(부동산계산기.com/developers/docs/<slug>)에서 DV-1669가 만들었다.",
     "- label: 문서 설명의 첫 마디(칸 이름, 필수 칸 안내에 쓴다).",
     "- required: 조건 없이 늘 필수인 칸만 True(문서의 'how=buy 필수'·'X일 때' 같은 조건부 필수는 False — API가 msg로 안내한다).",
     "- won: 문서가 '원 단위'·'원/㎡ 단위'라고 쓴 칸. 앱은 금액을 모두 만원으로 받으므로 realcalc.py가 ×10,000 해서 보낸다.",
     "  나머지 금액 칸은 만원 단위다. 취득세(acquisition)·양도세(transfer)의 금액 칸은 문서에 단위가 없고 예시가 원처럼 보이지만,",
     "  예시(850000000)로 부르면 '8,500,000,000,000'(원)으로 계산돼 실제로는 만원 단위다(DV-1666 실제 응답으로 확인).",
     "- date: YYYYMMDD 8자리 숫자 칸.",
     "- kind: items = 이름[n][필드] 반복 입력(fields) · list = 이름[n] 값 목록 · list2 = 이름[n][] 목록의 목록.",
     '"""',
     "",
     "SPEC: dict[str, dict] = {"]
for slug, e in out.items():
    L.append(f"    {slug!r}: {{")
    L.append(f"        'title': {e['title']!r},")
    L.append("        'params': [")
    for p in e["params"]:
        if p.get("kind") == "items":
            head = {k: v for k, v in p.items() if k != "fields"}
            L.append(f"            {{**{head!r}, 'fields': [")
            for f in p["fields"]:
                L.append(f"                {f!r},")
            L.append("            ]},")
        else:
            L.append(f"            {p!r},")
    L.append("        ],")
    L.append("    },")
L.append("}")
open(sys.argv[2], "w").write("\n".join(L) + "\n")
won = [(s, p["name"] if not p.get("fields") else f"{p['name']}[].{f['name']}") for s, e in out.items()
       for p in e["params"] for f in (p.get("fields") or [p]) if f["won"]]
req = sum(1 for e in out.values() for p in e["params"] if p["required"])
print(f"slugs={len(out)} won={won} required_top={req}")
for s, e in out.items():
    arr = [f"{p['name']}:{p['kind']}" for p in e["params"] if p.get("kind")]
    if arr:
        print(s, arr)
