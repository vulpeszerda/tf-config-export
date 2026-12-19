# ST-195 — Sentry moonlet-server 시험/운영 가르기, API 토큰 쓰기 범위 (2026-11-18)
출처: moonlet.DV-1170 (보낸 곳 /DV)
- Sentry moonlet-server 이벤트의 release는 시험도 main 커밋이라 release로 시험/운영을 못 가른다. 스택 파일 경로가 ~/srv/moonlet/app이면 운영, work/wt·work/moonlet이면 DV 시험이다(dvops.py sentry-issues가 보여 줌).
- SENTRY_AUTH_TOKEN은 이슈 상태 바꾸기(PUT organizations/stellaforge/issues/<id>/ status=ignored)가 HTTP 200으로 된다 — 쓰기 범위 있음. GET /api/0/ 범위 조회는 us.sentry.io에서 404.

합친 곳: facts/investigations.md "Moonlet 운영 환경 — Sentry(오류 모음 서비스)" 절 끝.
