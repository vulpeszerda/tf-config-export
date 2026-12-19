# ST-180 record (from /DV, source: moonlet.DV-1102, 2026-11-18, trace LEADER-877·878)

1. 그리핀 답 흘림 디버그 기록은 ~/srv/moonlet/data/cc/live-trace.jsonl(+ .1, 각 512KB까지 두 파일)에 남는다: start·live(엔진이 live 신호 보낼 때 글자 수)·get(서버가 /v1/sessions/{sid}를 받아 갈 때 글자 수, 턴 끝 60초 안이면 완성본)·end. 모든 backend가 같은 Engine._live 경로라 함께 기록된다(Moonlet PR #694, 1378b0e).
2. 보는 법: 배포 클론 server/에서 uv run python -m moonlet_server.ccengine.livetrace <세션> [턴] — 엔진 DB cc_events의 text·turn_end 줄과 시간순으로 나란히 보여 준다. get은 서버가 받은 시각이라 앱이 받은·드러낸 시각은 안 남는다.
