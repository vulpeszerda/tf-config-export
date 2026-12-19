# ST-324 (출처 moonlet.DV-6320, trace LEADER-1244) — 키체인 맞추기 첫 성공과 로그인 끊김 시기

받은 그대로(from /DV, record):
- moonlet-server.log의 "키체인으로 옮겼습니다" 줄: PR #985 반영(12-04 11:12) 뒤 2026-12-05 11:14:09 한 번뿐
- 키체인 맞추기는 claude auth status가 로그아웃일 때만 돈다(claude_login.py 99·115줄)
- OAuth session expired and could not be refreshed 실패: 12-04 06:50·08:50(반영 전), 12-04 19:50~12-05 10:50

요청 취지: 다음 Claude 로그인 끊김 조사 때 PR #985를 다시 의심하지 않으려고.
