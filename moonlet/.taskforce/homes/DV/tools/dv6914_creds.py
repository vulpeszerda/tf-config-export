"""DV-6914: Claude 인증 두 사본(맥 키체인 / ~/.claude/.credentials.json)의 '언제 쓰였나'만 본다(읽기 전용).

- 키체인: `security find-generic-password -s ...` 속성(mdat 등)만 — 비밀 값(-w·-g)은 읽지 않는다.
- 파일: 수정 시각과 claudeAiOauth.expiresAt(만료 시각)만. 토큰 값은 찍지 않는다.
"""
import datetime as dt
import json
import pathlib
import re
import subprocess

KST = dt.timezone(dt.timedelta(hours=9))
SERVICE = "Claude Code-credentials"

r = subprocess.run(["security", "find-generic-password", "-s", SERVICE], capture_output=True, text=True, timeout=10)
print(f"키체인 항목 종료 코드 {r.returncode}")
for ln in r.stdout.splitlines():
    if re.search(r'"(mdat|cdat|acct|svce)"', ln):
        print("  " + ln.strip())

p = pathlib.Path.home() / ".claude" / ".credentials.json"
if p.exists():
    st = p.stat()
    print(f"파일 수정 {dt.datetime.fromtimestamp(st.st_mtime, KST):%Y-%m-%d %H:%M:%S} KST")
    try:
        o = json.loads(p.read_text()).get("claudeAiOauth") or {}
        exp = o.get("expiresAt")
        if exp:
            print(f"파일 access 토큰 만료 {dt.datetime.fromtimestamp(exp / 1000, KST):%Y-%m-%d %H:%M:%S} KST")
        print(f"파일에 refresh 토큰 있음: {bool(o.get('refreshToken'))}")
    except ValueError:
        print("파일 JSON 아님")
else:
    print("파일 없음")
