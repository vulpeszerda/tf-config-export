"""DV-1467: issue가 닫힐 때까지 기다린다(읽기만).

  issue-wait <번호|engine:번호> <최대 초> [간격 초=600] — 닫혔으면 상태를 찍고 0, 시간이 다 되면 1. tf await·waits(초 0)로 걸어 두는 용도.
      번호만이면 Moonlet, engine:번호는 엔진 레포(taskforce-engine, DV-1874)
"""
import json
import subprocess
import time


def _state(n, repo):
    try:
        r = subprocess.run(["gh", "issue", "view", n, "-R", f"vulpeszerda/{repo}", "--json", "state,stateReason,closedAt,labels"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode:
            return {"error": r.stderr.strip()[-200:]}
        d = json.loads(r.stdout)
        d["labels"] = [x["name"] for x in d["labels"]]
        return d
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        return {"error": str(e)}


def main(a):
    if len(a) not in (2, 3):
        print(__doc__)
        return 2
    engine = a[0].startswith("engine:")
    n, repo = str(int(a[0].removeprefix("engine:"))), "taskforce-engine" if engine else "moonlet"
    end, step = time.time() + int(a[1]), int(a[2]) if len(a) > 2 else 600
    while True:
        s = _state(n, repo)
        if s.get("state") == "CLOSED":
            print(f"#{n} 닫힘: {s.get('stateReason')} {s.get('closedAt')} {s.get('labels')}")
            return 0
        if time.time() + step > end:
            print(f"#{n} 아직: {s} {time.strftime('%Y-%m-%d %H:%M:%S')}")
            return 1
        time.sleep(step)
