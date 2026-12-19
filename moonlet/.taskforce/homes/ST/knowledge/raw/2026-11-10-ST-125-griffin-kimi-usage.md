# ST-125: 그리핀 kimi backend 사용량 표시 조사 (DV-661)

- from: /DV, source: DV-661, trace: /:LEADER-644

## 원문
그리핀 kimi backend에 컨텍스트 표시를 넣으며 확인한 kimi CLI 2.5.2의 사실이다.

1. kimi 2.5.2 `-p` stream-json 출력에는 토큰·사용량 줄이 없다(turn.usage는 MoonshotAI/kimi-code#3080 제안, 미구현). 값은 `~/.kimi-code/sessions/*/<session_id>/agents/main/wire.jsonl`의 `usage.record`·`token_counting.turn_recorded`에 있다(비공식 꼴).
2. kimi `-p`는 도구를 쓴 턴의 뒤 호출 기록(wire.jsonl)을 `session.resume_hint` 줄을 낸 뒤 프로세스가 닫힐 때 마저 쓴다 — 프로세스 종료 뒤에 읽어야 맞는 값이다.
3. kimi acp(ACP 서버 모드)는 턴이 끝날 때마다 공식 `usage_update` 알림(`used`=지금 컨텍스트 토큰, `size`=모델 max_context_size)을 보낸다. 입력·출력 토큰과 비용은 주지 않는다(2.5.2 `dist/main.mjs` `emitUsageUpdate`).
