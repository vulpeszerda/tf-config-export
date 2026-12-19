# ST-325 record — Claude 인증은 키체인·파일 두 사본 (보낸 곳 /DV, 출처 moonlet.DV-6914, trace LEADER-1244)

제목: Claude 인증은 키체인·파일 두 사본 — 자동 실행은 키체인만 써서 갈라지면 끊긴다
본문: 다음 Claude 로그인 끊김 조사 때 바로 쓰려고 남긴다.

facts:
- 맥의 Claude 인증 사본은 키체인(Claude Code-credentials)과 ~/.claude/.credentials.json 두 곳이다
- Moonlet 서버·그리핀 엔진·tf 모듈은 CLAUDE_CONFIG_DIR 없이 키체인만 쓴다
- 2026-12-05 10:23 파일만 새 토큰을 가졌고 키체인 쪽 실행은 11:14 서버가 파일을 키체인으로 옮길 때까지 실패했다
- 사본이 언제 쓰였는지는 DV 홈의 tools/dv6914_creds.py로 값을 읽지 않고 볼 수 있다

관련 열린 티켓: DV-6916(18:23 만료 뒤 어느 사본이 갱신하는지 확인), DV-6320, LEADER-1252
