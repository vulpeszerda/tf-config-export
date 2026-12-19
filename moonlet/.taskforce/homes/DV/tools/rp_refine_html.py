"""DV-5950: rp-refine 결과 여러 개를 한 HTML(외부 파일 없음)로 — 턴마다 바뀐 문단을 원문·설정별 다듬은 글로 나란히.
  python3 tools/rp_refine_html.py <출력 html> <이름=json>…"""
import html
import json
import sys

out, runs = sys.argv[1], [a.split("=", 1) for a in sys.argv[2:]]
data = {name: {r["i"]: r for r in json.load(open(p))} for name, p in runs}
first = data[runs[0][0]]
h = ["<!doctype html><meta charset=utf-8><title>DV-5950 다듬기 전후</title><style>"
     "body{font-family:sans-serif;max-width:1400px;margin:20px auto;font-size:14px;line-height:1.6}"
     "table{border-collapse:collapse;width:100%;margin-bottom:24px}td,th{border:1px solid #ccc;padding:6px;vertical-align:top}"
     "th{background:#f2f2f2}td.same{color:#999}</style>",
     "<h1>롤플레이 답 다듬기 전후 (DV-5950)</h1><p>바뀐 문단만 싣는다. 회색 칸은 그 설정에서 원문 그대로인 문단이다. 따옴표 대사는 모든 설정에서 그대로였다.</p>"]
for i in sorted(first):
    paras = lambda t: [p for p in t.split("\n\n") if p.strip()]
    b = paras(first[i]["before"])
    afters = {n: paras(d[i]["after"]) for n, d in data.items()}
    h.append(f"<h2>턴 {i}</h2><table><tr><th>#</th><th>원문</th>" + "".join(f"<th>{html.escape(n)}</th>" for n in data) + "</tr>")
    for k, p in enumerate(b):
        cells = [(a[k] if k < len(a) else "") for a in afters.values()]
        if all(c.strip() == p.strip() for c in cells):
            continue
        h.append(f"<tr><td>{k}</td><td>{html.escape(p)}</td>" + "".join(
            f"<td class={'same' if c.strip() == p.strip() else 'chg'}>{html.escape(c)}</td>" for c in cells) + "</tr>")
    h.append("</table>")
open(out, "w").write("\n".join(h))
print(out)
