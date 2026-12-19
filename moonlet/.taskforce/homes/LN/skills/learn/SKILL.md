---
name: learn
description: 12시간마다 오는 learn 티켓을 처리할 때
---

# learn 처리

- 마지막 learn 위치를 Grep `^## .* · learn`(-n)으로 찾고, Read를 그 offset부터만 한다. 새 신호가 없으면 보류함 대조만 하고 끝낸다.
- 사람이 먼저 찾거나 고친 일(`사람이-먼저-찾음`)이 있으면 어느 모듈이 먼저 잡았어야 했는지 맞춰 본다.
- 근거가 더 필요하거나 제안을 쓰기 전이면 /ST에 recall(블로커로, RULES.md 참고).
- 상위 지식·원칙 개정 → /Leader decision(question · recommendation · reasons). 승인되면 /ST에 record.
- 특정 모듈의 플레이북·규칙·목표 → 그 모듈에 improve. R&R → /Leader decision.
- 원칙 개정이 아니어도 다음에도 쓸 사실을 밝혔으면 그 자리에서 /ST에 record(RULES.md 참고).
- 제안(improve·decision)을 보낼 때는 RULES.md "제안 형식"의 효과 기준을 따른다(body `## 효과 기준`, data effect,
  notes/effects.md에 기록).
- notes/effects.md에서 다시 볼 날이 지난 '재는 중' 항목을 돌아본다: 목표에 닿음 → signals.md에 한 줄 남기고
  effects.md에서 뺀다 · 줄었지만 못 미침 → 다시 볼 날을 한 번만 미룬다 · 안 줄었거나 재발 → 한 단계 위로
  다시 연다(플레이북이었으면 그 모듈에 규칙으로 improve, 규칙이었으면 /Leader에 엔진·구조 decision).
  재발 signal이 먼저 오면 날짜를 기다리지 않고 바로 다시 연다.
- 끝에 signals.md에 `## <날짜> <LN 티켓> · learn · <요약>` 항목을 붙인다(다음 learn의 시작점).
- 장부(signals.md·on-hold.md·effects.md)를 고쳤으면(위 항목을 붙였으면 늘 그렇다) done 직전에
  `python3 tools/gate-resync.py <티켓 보기 gate.command의 learn-gate.py 경로> <티켓ID>`를 돌린다. 안 돌리면 다음 learn 게이트가
  내 수정을 "장부가 바뀜"으로 보고 헛되이 claude를 띄운다(tf issue #526). 팩 경로를 직접 부르면 무인 실행에서 막힌다(#528). 막히면 결과에 적는다.
- signals.md 항목은 장부 태그·줄임 인용(`사람이-먼저-찾음`, "LN-134 기준" 등)을 그대로 써도 되지만, tf done 결과는
  처음 보는 사람이 읽으므로 거기 옮길 때는 뜻을 풀어 쓴다(skills/signal/SKILL.md, 층 규칙 1절).
