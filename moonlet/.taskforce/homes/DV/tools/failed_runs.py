"""실행 번호 구간의 `tf logs`를 모아 실패 실행을 원인별로 센다(DV-14632).

사용: python3 tools/failed_runs.py <첫 번호> <끝 번호> <출력 JSON>
예:   python3 tools/failed_runs.py 33370 34500 work/dv14632-failed.json
"""
import json
import subprocess
import sys
from collections import defaultdict


def main() -> None:
    first, last, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    rows = []
    allrows = []
    total = defaultdict(lambda: [0, 0.0])
    for n in range(first, last + 1):
        rid = f"R-{n:06d}"
        p = subprocess.run(["tf", "logs", rid], capture_output=True, text=True)
        if p.returncode != 0:
            continue
        try:
            log = json.loads(p.stdout)
            body = json.loads(log.get("stdout") or "{}")
        except (json.JSONDecodeError, TypeError):
            body = {}
            log = log if isinstance(log, dict) else {}
        usage = body.get("usage") or {}
        cost = float(usage.get("cost_usd") or 0)
        mod = log.get("module", "?")
        total[mod][0] += 1
        total[mod][1] += cost
        allrows.append([rid, log.get("status"), body.get("handled"), round(cost, 2),
                        usage.get("turns"), body.get("resumed"), body.get("cold_reason"),
                        body.get("failure")])
        if log.get("status") == "failed":
            rows.append({
                "run": rid,
                "module": mod,
                "handled": body.get("handled"),
                "failure": body.get("failure"),
                "error": (body.get("error") or log.get("stderr") or "")[:160],
                "exit": log.get("exit_code"),
                "cost": round(cost, 2),
                "turns": usage.get("turns"),
                "resumed": body.get("resumed"),
                "cold_reason": body.get("cold_reason"),
                "stalled": body.get("stalled"),
            })
    by = defaultdict(lambda: [0, 0.0])
    for r in rows:
        k = (r["module"], r["failure"] or "none")
        by[k][0] += 1
        by[k][1] += r["cost"]
    summary = {
        "all_runs_by_module": {m: [c, round(v, 2)] for m, (c, v) in total.items()},
        "failed_by_module_cause": {f"{m}|{f}": [c, round(v, 2)] for (m, f), (c, v) in by.items()},
        "failed": rows,
        "all": allrows,
    }
    with open(out, "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary["failed_by_module_cause"], ensure_ascii=False))
    print(json.dumps(summary["all_runs_by_module"], ensure_ascii=False))


if __name__ == "__main__":
    main()
