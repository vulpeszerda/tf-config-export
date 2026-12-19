"""DV-13622: 배포 클론 서버 코드(morning.py)로 공공데이터 API 넷을 그대로 불러 본다(dvops `morning-probe`).
배포 클론 가상환경에서 돈다 — 저장소 기본 경로(~/.secrets/vault.json)의 DATAGO_KEY. 키 값은 찍지 않고, 실패하면 HTTP 코드와
응답 본문 속 까닭 칸(returnReasonCode·returnAuthMsg·resultMsg 등)만 찍는다."""
import os
import re
import sys
import urllib.error
from datetime import datetime

sys.path.insert(0, os.getcwd())  # 배포 클론 server/(dvops가 cwd로 준다)
from moonlet_server import morning  # noqa: E402

if "--sentry" in sys.argv:  # 운영처럼 Sentry를 켠다(가짜 DSN — 닫힌 로컬 포트로, 이벤트는 어디에도 안 감)
    import sentry_sdk
    from moonlet_server import crash_report
    from moonlet_server.config import Settings
    crash_report.init_sentry(Settings(_env_file=None, sentry_dsn="http://public@127.0.0.1:9/1"))  # 배포 클론의 진짜 설정 그대로
    print("sentry 켬")
key = morning.datago_key()
print("key", "있음" if key else "없음", "길이", len(key or ""))
if not key:
    sys.exit(1)
now = datetime.now(morning.KST)
bad = 0
for name, fn in (("bus", lambda: morning.bus_text(morning.bus_arrivals(key, 10))), ("temp", lambda: morning.now_temp(key, now, 10)),
                 ("fcst", lambda: len(morning.forecast(key, now, 10))),
                 ("hol", lambda: sorted(morning.holidays(key, now.year, now.month, 10)))):
    try:
        print(name, "ok", fn())
    except urllib.error.HTTPError as e:
        bad += 1
        body = e.read()[:2000].decode("utf-8", "replace").replace(key, "***")
        why = re.findall(r"<(returnReasonCode|returnAuthMsg|resultMsg|resultCode|errMsg)>([^<]{0,80})<", body)
        print(name, "HTTPError", e.code, why or re.sub(r"\s+", " ", body)[:200])
    except Exception as e:
        bad += 1
        print(name, type(e).__name__, str(e).replace(key, "***")[:200])
sys.exit(1 if bad else 0)
