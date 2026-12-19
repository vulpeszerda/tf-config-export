"""DV-6912: backoff-alert.py 훅을 가짜 module.backoff 사건으로 시험(알림은 보내지 않음, 표시 파일은 work/ 임시).
사용: python3 tools/dv6912_hooktest.py <훅 스크립트 경로>"""
import json
import os
import subprocess
import sys

hook = sys.argv[1]
last = os.path.abspath("work/dv6912-test.last")
if os.path.exists(last):
    os.remove(last)
env = dict(os.environ, BACKOFF_ALERT_DRY="1", BACKOFF_ALERT_LAST=last)
cases = [("Leader", 5), ("Leader", 6), ("AU", 6), ("LN", 6), ("UX", 7), ("Leader", 6)]
alerts = 0
for module, attempt in cases:
    ev = {"type": "module.backoff", "module": module, "attempt": attempt, "seconds": 960, "failure": "auth"}
    r = subprocess.run([sys.executable, hook], input=json.dumps(ev) + "\n", capture_output=True, text=True, env=env, timeout=10)
    out = r.stdout.strip()
    alerts += bool(out)
    print(f"{module} attempt={attempt} → rc {r.returncode} {'알림: ' + out if out else '알림 없음'} {r.stderr.strip()[-200:]}")
print("알림 수", alerts, "(기대 1)")
sys.exit(0 if alerts == 1 else 1)
