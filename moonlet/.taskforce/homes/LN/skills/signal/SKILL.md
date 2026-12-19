---
name: signal
description: signal 티켓(완료 결과·사람 피드백·회고)을 처리할 때
---

# signal 처리 (subject = 원 티켓 · type = result/feedback/retro · note)

장부 읽고 쓰는 법은 skills/ledger/SKILL.md를 먼저 본다.
/Leader·모듈에 제안(improve·decision)을 쓰기 전과, 다음에도 쓸 사실을 밝혔을 때는 RULES.md의 recall/record를 따른다.

**결과(tf done)는 장부와 다른 글이다.** signals.md 안에서는 교훈 태그(`사람이-먼저-찾음` 등)나
"LN-134 기준"처럼 줄여 써도 되지만(장부는 LN 자신이 Grep으로 찾아 쓰는 메모), 결과는 이 티켓을 처음 보는
사람(Leader·AU·집주인)이 읽는다. 태그·인용을 결과에 쓸 때는 처음 나오는 자리에서 뜻을 풀어 쓴다(층 규칙 1절).
예: "사람이 먼저 찾은 화면 문제(장부 분류 `사람이-먼저-찾음`)", "같은 구체적 원인이 두 번째 나와야 제안한다는
기준(LN-134)".

1. signals.md 끝에 `## <날짜> <LN 티켓> · <type> · <한 줄 요약>` 아래 한두 줄로 적는다.
   첨부·refs의 요점도 옮겨 적는다 — 남의 티켓은 `tf show`로 못 열고 첨부는 지워질 수 있어, learn은 이 장부만 본다.
2. **묶음 signal**(Leader가 sweep 때 보냄, body 줄마다 `- <티켓> · result|보류 · <요약> · refs=<근거>`):
   제목 `## <날짜> <LN 티켓> · 묶음 N줄` 하나 아래 줄마다 한 줄. 배울 점·사람 작업·보류 줄만 길게.
   같은 교훈이 여러 줄이면 제안 하나로 묶는다.
   사람이 이미 먼저 고친 일이나 바로 왔어야 할 종류(사람 피드백·실패·결정 뒤집힘)가 섞여 있으면 /Leader에 improve(즉시 보낼 종류에 넣자).
3. **사람 작업**(UP-…)이 보이면 human-work.md에 종류별로 센다. 2회째면(실행·확인 부탁은 1회째부터, RULES.md) /Leader에 구조 개선 제안 —
   운영 규칙이 바뀌면 decision, Leader 일하는 방식이면 improve.
4. **보류**(note 첫 줄 `보류: <조건>`): on-hold.md에 `- <날짜> <subject> — <요약> · 다시 볼 조건: <조건>` 한 줄.
   조건이 사람이 먼저 찾거나 말해야 채워지는 것이면 넣지 말고 /Leader에 스스로 확인할 수 있는 조건으로 바꾸자고 improve.
5. **보류함 대조**: 새 신호로 채워진 조건이 있으면 /Leader에 decision(question = 다시 판정, reasons = 근거)을 보내고 그 줄을 지운다.
   LN이 직접 확인 못 하는 조건(엔진 재시작 등 — `tf observe` 못 씀)은 정황과 확인 방법(예: `tf observe --type engine.started`)을 적어 Leader에게 맡긴다.
6. 새 제안이 없으면 "장부에 적음 — 제안 없음(이유 한 줄)"으로 짧게 done. 이유에 장부 태그·인용이 들어가면 위처럼 풀어 쓴다.
