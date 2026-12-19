"""DV-14733: 끔/켬 실전 비교 집계 — 글은 옮기지 않고 숫자·키만."""
import json
import sys

d = sys.argv[1]


def rows(p):
    try:
        return [json.loads(x) for x in open(p) if x.strip()]
    except FileNotFoundError:
        return []


for lab in ("off", "on"):
    dirs = rows(f"{d}/{lab}-directives.jsonl")
    print(f"## {lab}: directives {len(dirs)}")
    if dirs:
        print(" keys:", sorted(dirs[0].keys()))
    for i, r in enumerate(dirs, 1):
        out = r.get("out") or ""
        cards = r.get("cards")
        print(f" t{i} seq={r.get('seq')} stall={r.get('stall')} odds={r.get('event_odds')} "
              f"plot={bool(r.get('plot'))}({len(r.get('plot') or '')}) slip={bool(r.get('slip'))} "
              f"cards={json.dumps(cards, ensure_ascii=False)[:160] if cards is not None else None} "
              f"out_len={len(out)} full={r.get('full_chars')} lim={r.get('limit')} "
              f"has전개={'전개' in out} has어긋남={'어긋난 것' in out}")
    dg = rows(f"{d}/{lab}-digest.jsonl")
    print(f" digest rows {len(dg)}")
    if dg:
        print(" digest keys:", sorted(dg[0].keys()))
    costs = [r.get("cost_usd") for r in dg if isinstance(r.get("cost_usd"), (int, float))]
    if costs:
        print(f" digest cost n={len(costs)} avg={sum(costs)/len(costs):.4f} max={max(costs):.4f}")
    for r in dg:
        print(f"  dg turn={r.get('turn') or r.get('seq')} open={len(r.get('thread_open') or [])} "
              f"close={len(r.get('thread_close') or [])} slip={bool(r.get('slip'))} cost={r.get('cost_usd')}")
    rec = json.load(open(f"{d}/{lab}.json"))
    for t in rec["turns"]:
        print(f"  ans t{t['i']} chars={t['chars']} expect={t.get('expect')} hit={t.get('expect_hit')}")
