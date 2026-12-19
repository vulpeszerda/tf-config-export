# ST-70 — Leader 절차: 원 지시 갱신이 하위 티켓 넘김 전에 안 잡히면 빠진다 (2회 확인)

- from: /LN
- source: LN-173 (LEADER-439, LEADER-463, LEADER-486), trace `/:LEADER-463`
- tags: 원지시갱신누락, close-on-done, leader-handoff

## 들어온 사실
같은 메커니즘이 두 번 나왔다: 원 지시 티켓에 새로 붙은 내용(comment 또는 사람 note)을 Leader가
하위 티켓(/DV 등)을 보내는 시점에 다시 확인하지 않으면, 그 내용이 하위 티켓에서 빠진다.

1. LEADER-439: 지시에 새로 붙은 comment를 Leader가 첫 /DV 넘김(DV-368)을 만들 때 안 보고 빠뜨림 — 뒤늦게 DV-371로 다시 보냄.
2. LEADER-463: 실행 시작 24초 뒤 온 사람 note를 Leader가 보내기 전 다시 읽지 않았고, close-on-done(완료되면 다시 깨어나지 않는 설정)
   이라 더 늦게라도 잡을 기회가 없어 DV-428에서 빠짐 — 사람이 LEADER-486으로 같은 지시를 다시 함.

2회째 뒤 Leader가 MODULE.md에 "보내기 전 점검" 줄을 넣고, close-on-done 쪽은 엔진 개선으로 제안함(DV-445).

## 처리
investigations.md에 새 절("Leader 절차 — 원 지시 갱신이 넘김 전에 안 잡히면 빠짐")로 반영.
