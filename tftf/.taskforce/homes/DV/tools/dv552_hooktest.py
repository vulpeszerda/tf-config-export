"""DV-552 시험: 훅 스크립트에 가짜 쉼 사건을 차례로 넣고 상태를 출력한다(DV 홈 안 .taskforce/hook-state에 씀)."""
import json
import subprocess
import sys

SCRIPT = "/Users/stella/workspace/tftf/hooks/backoff-alert.py"
evs = [("module.backoff", 1, "2026-12-05T12:00:00"), ("module.backoff_ended", 1, "2026-12-05T12:01:00"),
       ("module.backoff", 7, "2026-12-05T13:00:00"), ("module.backoff", 8, "2026-12-05T13:30:00"),
       ("module.backoff_ended", 8, "2026-12-05T14:00:00"), ("module.backoff", 9, "2026-12-05T14:01:00"),
       ("module.backoff", 1, "2026-12-05T15:00:00")]
only = sys.argv[1:] and int(sys.argv[1])
for i, (t, n, at) in enumerate(evs):
    if only and i + 1 > only:
        break
    ev = {"seq": i, "at": at, "type": t, "module": "TEST", "attempt": n, "failure": "auth", "run": "R-TEST"}
    r = subprocess.run([sys.executable, SCRIPT], input=json.dumps(ev) + "\n", text=True, capture_output=True)
    with open(".taskforce/hook-state/backoff-alert.json") as f:
        st = json.load(f)["TEST"]
    print(t, n, "rc", r.returncode, r.stderr.strip()[-200:], "| notified", st["notified"], "first", st["first_at"])
