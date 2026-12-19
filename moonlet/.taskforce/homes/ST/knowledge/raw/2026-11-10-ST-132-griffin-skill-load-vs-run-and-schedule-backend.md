# ST-132 (from DV-697) — 그리핀 스킬 불러오기≠실행, 예약 backend, 한 번짜리 알림 실측 명령

- source: moonlet.DV-697
- tags: griffin, 예약

## facts
- 그리핀 스킬은 불러오기(Skill 도구)만으로는 아무 일도 안 한다. Haiku 예약 세션이 moonlet-notify를 불러오기만 하고 명령을 안 돌린 채 보냈다고 답한 적이 있다. 스킬 글·예약 프롬프트에는 실행할 명령 자체를 적는다(DV-697, PR #461).
- 그리핀 예약이 연 세션은 예약을 만든 세션의 backend와 상관없이 늘 claude로 열린다(model·effort만 물려받음, Moonlet issue #464).
- 운영에서 한 번짜리 예약·알림 실측: python3 bin/dvops.py cc-live-once-notify <ID> [claude|codex|codex-now]. 시험 레포·세션은 지우고, 집주인 휴대폰에 [시험] 알림이 하나 간다.
