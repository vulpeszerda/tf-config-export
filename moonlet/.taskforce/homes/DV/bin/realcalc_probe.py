"""DV-1677: 작업본 server/의 realcalc.calculate를 로그인 없이 한 번 불러 외부 API가 키로 응답하는지 본다.

키는 작업본 server/.env(운영 server.env로의 symlink)에서 설정 코드가 읽는다. 키 값은 찍지 않는다.
찍는 것: 키 있나(예/아니오), ok, 표 수, 첫 표 제목, message, 서버 경고 줄(키를 지운 것).
0 성공 · 1 실패.
"""
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.getcwd())  # 작업본 server/ (dvops가 cwd로 준다)
from moonlet_server import realcalc
from moonlet_server.config import get_settings

key = get_settings().realcalc_api_key or ""


class _Scrub(logging.Handler):
    def emit(self, rec):
        print("  로그:", realcalc._scrub(rec.getMessage(), key)[:300])


realcalc.log.addHandler(_Scrub())
realcalc.log.setLevel(logging.INFO)

slug = sys.argv[1] if len(sys.argv) > 1 else "loan"
params = {"amount": 30000, "rate": 4.2, "repayType": "pSame", "period": 360} if slug == "loan" else {}
print("키 있음:", "예" if key else "아니오", "· 계산기:", slug)
r = asyncio.run(realcalc.calculate(slug, params))
print("ok:", r.ok, "· 표:", len(r.tables), "· message:", realcalc._scrub(r.message or "", key)[:200])
if r.tables:
    t = r.tables[0]
    print("첫 표:", realcalc._scrub(str(t.get("title") or t.get("name") or list(t)[:5]), key)[:200])
sys.exit(0 if r.ok else 1)
