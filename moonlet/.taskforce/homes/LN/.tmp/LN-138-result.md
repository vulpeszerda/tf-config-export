LN의 플레이북에 /ST(기억 모듈) recall/record를 넣었다

/ST는 모듈이 조사해 배운 것을 저장(record)·조회(recall)하게 만든 모듈인데, LN을 포함해 recall이 0건이었다(LEADER-307·UP-144·UP-146·ST-7).
RULES.md와 learn·signal 스킬을 고쳐, LN이 제안을 쓰기 전에는 recall로 집주인 결정을 먼저 확인하고, 조사로 밝힌 재사용 가능한 사실은 record로 남기게 했다.

## 바뀐 것
- RULES.md: '제안을 쓰기 전에 /ST recall' · '다음에도 쓸 사실은 /ST record' 두 항목을 페르소나 규칙으로 추가(근거: LEADER-307·UP-144·UP-146·ST-7).
- skills/learn/SKILL.md: recall을 '근거가 더 필요할 때'뿐 아니라 '제안을 쓰기 전'으로 넓히고, 원칙 개정 승인 없이도 사실이면 그 자리에서 record하는 줄 추가.
- skills/signal/SKILL.md: 제안(improve·decision) 전 recall, 사실 발견 시 record를 RULES.md 참고로 안내.
- 새 스크립트·형식은 만들지 않았다(판정대로 플레이북 고쳐 쓰기만).

## 확인
- /ST accepts 스키마(tf dir) 확인: record={facts[],source,tags?}, recall={query,scope?} — 문서의 예시와 일치.
- 다시 볼 조건(티켓 판정대로): 다음 /AU audit에서 LN의 recall·record 건수를 본다.
