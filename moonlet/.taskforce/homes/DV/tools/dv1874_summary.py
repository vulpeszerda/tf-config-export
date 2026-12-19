"""DV-1874 마무리: work/gatelog.jsonl(+.1)에서 저장된 made로 타이머별 지연·쉼 중 줄·늦은 줄을 요약한다(tf show를 부르지 않음)."""
import json, os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin"))
import dvops_gatelog as g

rs = []
for p in (g.LOG + ".1", g.LOG):
    if os.path.exists(p):
        with open(p) as f:
            rs += [json.loads(x) for x in f if x.strip()]
rs.sort(key=lambda r: r["at"])
hm = lambda t: time.strftime("%m-%d %H:%M:%S", time.localtime(t))
print(f"줄 {len(rs)} · {hm(rs[0]['at'])} ~ {hm(rs[-1]['at'])}")
t = g.timed(rs)
print(f"지연 잰 줄(티켓 첫 게이트, 쉼·옛 엔진 뺌) {len(t)}")
for k in sorted({r['kind'] for r in rs}):
    d = [r["at"] - r["made"] for r in t if r["kind"] == k]
    n = sum(1 for r in rs if r["kind"] == k)
    if d:
        d.sort()
        print(f"{k}: 줄 {n} · 잰 {len(d)} · 중앙 {d[len(d)//2]:.1f}초 · 가장 늦음 {d[-1]/60:.1f}분 · 1분 넘음 {sum(x >= 60 for x in d)}")
print("doing 분포:", {v: sum(1 for r in t if (r['doing'] or 0) == v) for v in sorted({r['doing'] or 0 for r in t})})
rest = [r for r in rs if r["rest"]]
print(f"쉼 중 줄 {len(rest)}")
blk = []
for r in rest:
    if blk and r["at"] - blk[-1][-1]["at"] > 900:
        blk.append([r])
    elif blk:
        blk[-1].append(r)
    else:
        blk.append([r])
for b in blk:
    late = [x["at"] - x["made"] for x in b if x.get("made")]
    kinds = {}
    for x in b:
        kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
    print(f"  쉼 묶음 {hm(b[0]['at'])} ~ {hm(b[-1]['at'])} · {len(b)}번 {kinds} · 가장 늦음 {max(late, default=0):.1f}초")
print("1분 넘게 늦은 줄:")
for r in t:
    if r["at"] - r["made"] >= 60:
        print(f"  {r['kind']} {r['ticket']} 생김 {hm(r['made'])} 시작 {hm(r['at'])} {(r['at']-r['made'])/60:.1f}분 doing {r['doing']}")
print("pending 줄", sum(r["pending"] for r in rs))
