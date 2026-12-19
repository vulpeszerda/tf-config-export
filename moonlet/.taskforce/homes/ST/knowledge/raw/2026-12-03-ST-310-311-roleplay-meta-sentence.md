# ST-311(/DV, 출처 DV-5508) · ST-310(/LN, 출처 LN-312) — 롤플레이 진행 안내 문장

## ST-311 (from /DV, source moonlet.DV-5508)
- grok backend(server/moonlet_server/ccengine/backends/grok.py)는 도구 호출 앞에 쓴 글도 text 이벤트로 내보내 화면에 보인다
- 세션 340 1~5턴의 진행 안내 문장은 tools/rp turn 호출 바로 앞(같은 ms) text 이벤트였다(dvops.py cc-events 340)
- AGENTS.md에 첫 동작은 rp turn, 그 앞에 한 글자도 쓰지 말라고 적은 뒤(롤플레이 레포 f5c2716) 세션 342 12턴에서 도구 앞 글 0번
- 다시 나오면 grok backend에서 롤플레이 세션만 마지막 도구 호출 앞 글을 거르는 것이 다음 방법(맡김 moonlet.DV-5520)

## ST-310 (from /LN, source moonlet.LN-312)
- grok(그리핀 롤플레이)은 AGENTS.md에 적은 금지 지침만으로는 진행 안내 문장(장면 진행을 설명하는 메타 문장)을 막지 못했다 — 출력 단계에서 걸러야 한다(DV-5474 → DV-5508).
- 롤플레이 답에 카드를 "하나 이상 녹여라"로 강제하거나 되풀이 소재(명사)를 금지하면, 억지 사용과 지금 이어지는 화제 차단으로 대화가 부자연스러워졌다 — 집주인 정정(LEADER-1213): 카드는 어울릴 때만, 이어지는 화제는 금지하지 않는다.

## 합친 곳
- facts/investigations.md 그리핀 절 — 원인·어긋남(LN은 지침으로 못 막음, DV는 구체 지침 뒤 0번)·다음 방법
- facts/owner-decisions.md 그리핀 롤플레이 — LEADER-1213 말투 정정
