# ST-215 — claude --prompt-suggestions 추천 안 옴, 다른 CLI도 기능 없음, resume 턴 비용 필드(실측, DV-1428)

출처: moonlet.DV-1428 (trace LEADER-973 그리핀 입력어 추천 검토), 기록 요청 /DV, 2026-11-21

- claude CLI 2.1.327(구독 로그인)에서 --prompt-suggestions를 켜도 print/stream-json 모드에서 prompt_suggestion 메시지가 오지 않는다(6가지 설정 13턴, 2026-11-21). 추가 모델 호출도 없다. 다시 재기: python3 bin/dvops.py prompt-sug <ID> var A (DV 홈)
- codex·grok·kimi CLI 도움말에는 다음 입력 추천 기능이 없다(2026-11-21)
- claude --resume 턴의 result.total_cost_usd와 modelUsage는 대화 누계이고, usage는 그 턴 값이다
