# ST-66 원천 — Claude Code 컨텍스트 창 크기 (DV-429)

- Claude Code stream-json의 result 줄에 modelUsage.<모델>.contextWindow가 온다(2026-11-06 haiku로 200000 확인). result.usage는 턴 안 모든 호출의 합이라 컨텍스트 크기로 쓰면 부풀려진다 — 컨텍스트는 마지막 본 대화 assistant 줄 usage의 input+cache_read+cache_creation.
- 그리핀 세션 엔진에서 /compact만 보낸 턴은 assistant 응답이 없어 턴 끝 줄에 컨텍스트 %가 없다(다음 턴부터 다시 나옴). 짧은 대화는 시스템 프롬프트만 약 23k 토큰이라 압축해도 값이 거의 안 줄어든다.

source: DV-429
