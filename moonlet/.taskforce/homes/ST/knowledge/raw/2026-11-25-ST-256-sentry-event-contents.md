# ST-256 원천 — Sentry 이벤트에 실리는 것과 이벤트 점검 명령

## ST-256 (from /DV, source moonlet.DV-1788, 2026-11-25, trace LEADER-1081)
- 2026-11-25 PR #879(d118d48)부터 Moonlet 서버 Sentry 이벤트에 지역 변수·요청 본문·쿼리·명령 인자·SQL 값이 없다. 예외 문구와 ERROR 로그 글은 그대로 나간다.
- Sentry 이벤트에 비밀 꼴 칸이 있었는지는 DV의 dvops.py sentry-leak-scan <프로젝트>로 값 없이 건수·날짜만 본다.

보낸 이유: 다음 Sentry 조사와 주식 메뉴 구현이 같은 확인을 되풀이하지 않게.
DV-1788은 기록 때 doing이었고 본문은 ST 권한으로 볼 수 없어, 위는 record 티켓에 적힌 그대로다.

합친 곳: facts/investigations.md "Moonlet 운영 환경 — Sentry(오류 모음 서비스)" 절 끝.
