# 같은 모듈이 N번째 이어서 쉬게 되면 사람에게 한 번 알린다(tf docs/ENGINE.md 예시, tf issue #500 · moonlet.DV-6912).
# 엔진 훅이 module.backoff 사건 한 줄(JSON)을 stdin으로 준다. claude가 막혀도 엔진 코드로 돈다.
# moonlet tf의 claude 모듈(Leader·LN·AU·UX)은 한 로그인을 같이 쓰므로 거의 같은 때 N번째 쉼에 닿는다
# — 2시간 안에 이미 알렸으면 다시 알리지 않는다(끊김 한 번에 알림 한 번).
import json
import os
import subprocess
import sys
import time

N = 6  # 쉼 1·2·4·8·16·30분(tempfail_backoff_max 30m) — 끊김 약 31분째
QUIET = 2 * 3600
LAST = os.environ.get("BACKOFF_ALERT_LAST") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "backoff-alert.last")

ev = json.loads(sys.stdin.readline())
if ev.get("attempt") != N:
    sys.exit(0)
try:
    last = float(open(LAST).read().strip() or 0)
except (OSError, ValueError):
    last = 0.0
if time.time() - last < QUIET:
    sys.exit(0)
with open(LAST, "w") as f:
    f.write(str(time.time()))
msg = f"{ev.get('module')} 모듈이 {N}번째 쉼 중(종류 {ev.get('failure')}) — Claude 로그인·사용량을 확인하세요"
if os.environ.get("BACKOFF_ALERT_DRY"):  # 시험용: 알림 대신 출력
    print(msg)
    sys.exit(0)
subprocess.run(["osascript", "-e", f"display notification {json.dumps(msg, ensure_ascii=False)} with title \"moonlet tf\""],
               check=True, timeout=4)
