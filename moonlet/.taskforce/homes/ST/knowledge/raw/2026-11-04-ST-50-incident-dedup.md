# ST-50 — Leader 절차: 같은 사건 incident는 ID가 달라도 DV 조사를 하나만 둔다

- from: /Leader
- source: LEADER-431
- tags: incident, 중복조사-같은사건반복

## 들어온 사실
같은 엔진 이상(tf 업그레이드가 GitHub SSH 실패로 막힘)이 incident(엔진 이상 알림)로 7번 들어왔고,
그때마다 새 incident ID가 붙어 /DV(개발 모듈) 조사가 4번 중복으로 생겼다.
Leader 플레이북의 incident 절차를 다음처럼 고쳤다:

- 같은 사건인지는 incident ID가 아니라 제목·원인으로 본다.
- 같은 사건의 /DV 조사가 열려 있으면 새 조사를 보내지 않고 `tf block`으로 그 조사 뒤에 선다. 조사가 이미 끝났으면 그 결과로 답한다.
- 조사가 끝난 뒤에도 같은 사건이 다시 들어오면 @up에 알린다.
- 이 절차는 Leader `MODULE.md`의 "받는 일 > incident" 줄에 있다.

## 처리
investigations.md에 새 절("Leader 절차 — incident 중복 조사 방지")로 반영.
