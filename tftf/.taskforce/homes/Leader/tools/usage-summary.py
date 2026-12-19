"""usage-report 집계: tf observe --usage·--stats를 한 번에 뽑아 보고에 쓸 값만 짧게 낸다(LEADER-1303).
쓰는 법: python3 tools/usage-summary.py <since> <until> <work 폴더> [티켓 수=10]
원본은 <work 폴더>/usage.json·stats.json에 남는다 — 더 볼 칸이 있으면 그 파일을 jq로.
비용 구성은 토큰 × 단가 비율(입력 1 : 출력 5 : 캐시 쓰기 1.25 : 캐시 읽기 0.1, Opus 기준)로 셈한다."""
import json
import os
import subprocess
import sys

since, until, out = sys.argv[1], sys.argv[2], sys.argv[3]
top = int(sys.argv[4]) if len(sys.argv) > 4 else 10
os.makedirs(out, exist_ok=True)


def observe(args, name):
    path = os.path.join(out, name)
    with open(path, "w") as f:
        subprocess.run(["tf", "observe", *args, "--since", since, "--until", until], stdout=f, check=True)
    return json.load(open(path))


u = observe(["--usage", "--limit", str(max(top, 15))], "usage.json")
s = observe(["--stats"], "stats.json")
t = u["total"]

KINDS = {"input_tokens": 1, "output_tokens": 5, "cache_creation_input_tokens": 1.25, "cache_read_input_tokens": 0.1}
tok_sum = sum(t[k] for k in KINDS) or 1
w = {k: t[k] * r for k, r in KINDS.items()}
w_sum = sum(w.values()) or 1
cost = t["cost_usd"] or 0


def pct(a, b):
    return round(100 * a / b, 1) if b else 0


mods = {}
kinds = []
for g in s["groups"]:
    c = g["usage"]["cost_usd"]
    if c <= 0:
        continue
    m = mods.setdefault(g["to"], {"cost": 0, "turns": 0, "runs": 0})
    m["cost"] += c
    m["turns"] += g["usage"]["turns"]
    m["runs"] += g["usage"]["runs"]
    kinds.append({"to": g["to"], "kind": g["kind"], "runs": g["usage"]["runs"], "turns": g["usage"]["turns"],
                  "cost": round(c, 2), "pct": pct(c, cost), "failed_cost": round(g["usage"]["failed"]["cost_usd"], 2)})
tools_total = sum(v["added_tokens"] for v in t["tools"].values()) or 1

res = {
    "range": f"{since} ~ {until}",
    "total": {"cost": round(cost, 2), "runs": t["runs"], "failed_runs": t["failed_runs"], "turns": t["turns"],
              "tickets": t["tickets"], "tokens": tok_sum,
              "tokens_pct": {k: pct(t[k], tok_sum) for k in KINDS},
              "cost_pct": {k: pct(v, w_sum) for k, v in w.items()},
              "failed_cost": round(s["total"]["usage"]["failed"]["cost_usd"], 2)},
    "modules": {k: {"cost": round(v["cost"], 2), "pct": pct(v["cost"], cost), "runs": v["runs"], "turns": v["turns"]}
                for k, v in sorted(mods.items(), key=lambda x: -x[1]["cost"])},
    "kinds": sorted(kinds, key=lambda x: -x["cost"]),
    "tickets": [{"ticket": k["ticket"], "kind": k["kind"], "title": (k["title"] or "")[:50], "runs": k["runs"],
                 "failed": k["failed_runs"], "turns": k["turns"], "cost": round(k["cost_usd"], 2)}
                for k in [x for x in u["tickets"] if x["ticket"] and x["turns"]][:top]],  # 티켓 없는 스크립트 실행·게이트 실행 제외
    "tools": [{"tool": k, "calls": v["calls"], "added": v["added_tokens"], "pct": pct(v["added_tokens"], tools_total)}
              for k, v in list(t["tools"].items())[:8]],
    "largest": [{"tool": r["tool"], "ticket": r["ticket"], "chars": r["chars"], "target": (r["target"] or "")[:60]}
                for r in t["largest_results"][:6]],
}
# 대화에 남는 글을 줄이려고 항목 하나에 한 줄로 낸다
for k, v in res.items():
    rows = v.items() if k == "modules" else (enumerate(v) if isinstance(v, list) else None)
    if rows is None:
        print(k, json.dumps(v, ensure_ascii=False, separators=(",", ":")))
        continue
    print(f"## {k}")
    for _, r in rows:
        print(json.dumps(r if k != "modules" else {"to": _, **r}, ensure_ascii=False, separators=(",", ":")))
