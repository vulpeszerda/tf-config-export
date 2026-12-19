"""failed_runs.py 출력에서 실패 실행마다 같은 티켓의 다음 실행들을 보여 준다(DV-14632).

사용: python3 tools/run_followups.py work/dv14632-failed.json
"""
import json
import sys

d = json.load(open(sys.argv[1]))
allrows = d["all"]
resumed_cost = cold_cost = 0.0
for f in d["failed"]:
    t = (f["handled"] or [None])[0]
    after = [r for r in allrows if r[0] > f["run"] and r[2] and t in r[2]]
    print(f'{f["run"]} {t} fail ${f["cost"]} turns={f["turns"]} resumed={f["resumed"]}/{f["cold_reason"]}')
    for r in after[:3]:
        print(f'   -> {r[0]} {r[1]} ${r[3]} turns={r[4]} resumed={r[5]}/{r[6]} fail={r[7]}')
        if r is after[0]:
            if r[5]:
                resumed_cost += r[3]
            else:
                cold_cost += r[3]
print(f"next-run resumed cost={resumed_cost:.2f} cold cost={cold_cost:.2f}")
res = [r for r in allrows if r[5]]
print("all runs resumed:", len(res), "of", len(allrows))
