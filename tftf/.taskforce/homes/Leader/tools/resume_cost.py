"""usage-report 보조: resumed(이어 붙인) 실행의 cost_usd가 세션 누적값이라(LEADER-1240 발견) 누적을 뺀 비용을 셈한다.
쓰는 법: python3 tools/resume_cost.py <tf observe --type run.ended 출력 JSON> <구간 끝 YYYY-MM-DD>
엔진이 고쳐지면(DV engine-issue, LEADER-1240) 지운다."""
import json
import sys

P = {"in": 5, "out": 25, "cw": 6.25, "cr": 0.5}  # 100만 토큰당 $ (Opus)
ev = json.load(open(sys.argv[1]))
until = sys.argv[2]
runs = sorted((e for e in ev if e["at"] < until and (e.get("summary") or {}).get("backend")), key=lambda e: e["at"])
prev, mod, tick = {}, {}, {}
out = {"cold": {"n": 0, "reported": 0.0, "calc": 0.0}, "resumed": {"n": 0, "reported": 0.0, "increment": 0.0, "calc": 0.0}}
for e in runs:
    s = e["summary"]
    u = s.get("usage") or {}
    c = u.get("cost_usd") or 0
    calc = (u.get("input_tokens", 0) * P["in"] + u.get("output_tokens", 0) * P["out"]
            + u.get("cache_creation_input_tokens", 0) * P["cw"] + u.get("cache_read_input_tokens", 0) * P["cr"]) / 1e6
    key = (s.get("handled") or ["?"])[0]
    if s.get("resumed") and key in prev:
        g = out["resumed"]
        g["increment"] += c - prev[key]
    else:
        g = out["cold"]
    real = c - prev[key] if g is out["resumed"] else c
    mod[e.get("module")] = mod.get(e.get("module"), 0) + real
    tick[key] = tick.get(key, 0) + real
    g["n"] += 1
    g["reported"] += c
    g["calc"] += calc
    prev[key] = c
dedup = out["cold"]["reported"] + out["resumed"]["increment"]
print(json.dumps({"reported": round(out["cold"]["reported"] + out["resumed"]["reported"], 2), "dedup": round(dedup, 2),
                  **{k: {kk: round(v, 2) for kk, v in g.items()} for k, g in out.items()},
                  "modules": {k: round(v, 2) for k, v in sorted(mod.items(), key=lambda x: -x[1])},
                  "tickets": {k: round(v, 2) for k, v in sorted(tick.items(), key=lambda x: -x[1])[:12]}}, ensure_ascii=False))
