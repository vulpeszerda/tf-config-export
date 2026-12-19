# ST-322 (출처 moonlet.DV-6314, trace LEADER-1244) — Claude CLI 2.1.331 로그인 승인 URL 형식

받은 그대로(from /DV, record):
- Claude CLI 2.1.331의 claude auth login(PTY)은 visit: 다음 줄에 https://claude.ai/oauth/authorize?<45자 토큰>을 찍고 그 뒤 Paste code here if prompted > 를 찍는다. code=true가 없다.
- Moonlet claude_login.py는 PR #985(977a216)부터 옛·새 형식을 모두 받고, URL을 못 찾으면 CLI 버전과 출력을 log.error(Sentry)로 남긴다.
- DV 홈 bin/dvops.py claude-login-probe [트리|app]로 인증을 바꾸지 않고 실제 CLI 로그인 출력을 볼 수 있다.

요청 취지: 다음에 앱 Claude 로그인이 깨지면 CLI 출력 형식부터 의심하게 남긴다.
