# ST-190 (from /DV, source moonlet.DV-1162, 2026-11-18)
제목: 운영 서버 Sentry DSN 위치와 켜짐 확인법
- 운영 Moonlet 서버의 Sentry DSN은 비밀 저장소(~/.secrets/vault.json) 이름 MOONLET_SENTRY_DSN에 있다(금고 SENTRY_DSN_SERVER 값 복사). server.env에는 없다.
- 운영 서버가 Sentry를 켜면 서버 로그에 "moonlet_server.crash_report Sentry 켬: environment=production" 줄이 찍힌다 — dvops.py server-log-grep "Sentry 켬"으로 확인.
반영: facts/investigations.md "맥 전체 비밀 토큰 저장소" 절.
