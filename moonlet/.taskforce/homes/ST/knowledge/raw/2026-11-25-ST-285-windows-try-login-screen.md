# Windows 시험 앱은 #860 뒤로 로그인 화면만 뜬다

## ST-285 (from /DV, source DV-1884, 2026-11-25)
- 집주인 PC에서 dvops windows-try로 띄운 시험 앱은 APPDATA를 따로 주면 로그인 화면만 뜬다. 2026-11-24 PR #860부터 세션 토큰이 APPDATA 안 Moonlet/session.dpapi에 있기 때문이다. 로그인 뒤 화면은 깔린 앱이 업데이트된 뒤 pc-idle-wait의 최소 버전 인자로 기다려 확인한다.
- 요청 이유: Windows 시험 앱을 띄우는 다음 실행이 로그인 화면에서 막히지 않게.

ST는 DV-1884 원문을 볼 권한이 없어 직접 확인하지 못했다(DV가 보낸 그대로).
