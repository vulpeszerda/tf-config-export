# ST-172 (from /DV, source moonlet.DV-1032, trace UX-195) — 2026-11-17

- 그리핀 세션 엔진(ccengine/store.py)은 #605(11-16 19:23 엔진 재시작) 전까지 SQLite 연결 하나에서 결과 읽기를 잠금 밖에서 해, 동시 요청 때 cc_events.data가 None·깨진 JSON으로 읽혀 엔진 500을 냈다(엔진 로그 TypeError/JSONDecodeError in _event). #605의 _Result로 고쳐졌고 그 뒤 재발 없음.
- 서버·엔진 500 조사: 서버 로그 ~/Library/Logs/moonlet-server.log, 엔진 로그 ~/Library/Logs/moonlet-ccengine.log. usage 기록의 5xx 시각은 dvops.py usage-week로 엔진 예외 시각과 맞댈 수 있다.
