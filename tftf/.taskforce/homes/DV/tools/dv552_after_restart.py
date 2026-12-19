"""DV-552 재시작 뒤 확인(tf await로 엔진 환경에서 돈다).
1) tftf 엔진(`tftf/.venv/bin/taskforce run`)이 재시작 요청(11:41:36) 뒤에 다시 떴는지 ps로 본다(최대 15분 기다림).
2) 엔진과 같은 환경에서, 훅 설정과 같은 해석기·스크립트로 가짜 module.backoff(attempt 8)를 넣어 화면 알림이 뜨는지
   종료 코드·알림 기록·화면 캡처로 확인한다(상태는 work/dv552-e2e 안에 따로 — 실제 hook-state는 건드리지 않음)."""
import datetime
import json
import os
import subprocess
import sys
import time

REQ = datetime.datetime(2026, 12, 5, 11, 41, 36)
PY = "/Users/stella/workspace/tftf/.venv/bin/python"
HOOK = "/Users/stella/workspace/tftf/hooks/backoff-alert.py"
OUT = os.path.abspath("work/dv552-e2e")


def engine_start():
    ps = subprocess.run(["ps", "-axo", "lstart=,command="], capture_output=True, text=True,
                        env=dict(os.environ, LC_ALL="C", LANG="C")).stdout  # 한국어 로케일이면 날짜가 한글로 나온다
    for line in ps.splitlines():
        if "/workspace/tftf/.venv/bin/taskforce run" in line:
            return datetime.datetime.strptime(" ".join(line.split()[:5]), "%a %b %d %H:%M:%S %Y")
    return None


# 3번째 시도: 엔진은 os.execv로 같은 PID에서 다시 뜨므로 ps 시작 시각은 바뀌지 않는다(server.py run 주석).
# 재시작 여부는 DV 실행이 다시 디스패치된 것(재시작 예약 중엔 디스패치가 멈춤)으로 따로 확인했다. 여기서는 훅만 시험한다.
print("ps 시작 시각(참고, execv라 안 바뀜)", engine_start())
os.makedirs(OUT, exist_ok=True)
ev = {"seq": 0, "at": datetime.datetime.now().isoformat(timespec="seconds"), "type": "module.backoff",
      "module": "DV552-TEST", "attempt": 8, "failure": "auth", "run": "R-TEST"}
r = subprocess.run([PY, HOOK], input=json.dumps(ev) + "\n", text=True, capture_output=True, cwd=OUT)
print("훅 스크립트 종료 코드", r.returncode, r.stderr[-500:])
time.sleep(1.5)
c = subprocess.run(["screencapture", "-x", os.path.join(OUT, "shot.png")], capture_output=True, text=True)
print("캡처 종료 코드", c.returncode, c.stderr[-300:])
try:
    with open(os.path.join(OUT, ".taskforce", "hook-state", "backoff-alert.log"), encoding="utf-8") as f:
        print("알림 기록:", f.read().strip())
except OSError as e:
    print("알림 기록 없음", e)
sys.exit(r.returncode)
