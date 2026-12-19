---
name: design-issue
description: "진행 건을 Moonlet GitHub issue로 올릴 때(갈래 A, 또는 사람이 진행으로 정한 갈래 B)"
---

# 스킬: design-issue — 개선안을 Moonlet GitHub issue로 올리기

갈래 A(사람 지적·작은 SDUI 수정) 진행 건, 또는 갈래 B에서 사람이 "진행"으로 정한 건을 issue로 올릴 때 읽는다.

## 초안
`designs/UX-<n>-<route>-<번호>.md`에 층 규칙 1절대로 쓴다.
1. 첫 줄 요약.
2. 문제: 지금 모습을 글로, 근거 수치(대비·sp·dp, 동작 우선순위 문제면 스냅샷 위치나 첫 화면 표의 누적 dp). 이용 기록 요약에 수치가 있으면 한 줄(예: "지난 7일 열기 40회 중 25회가 5초 안에 떠남(이용 기록 요약 <날짜 시각>)").
3. 바꾼 모습(글).
4. **변경 명세**: 파일·노드·속성 전/후 값 표, 쓰는 DS 컴포넌트·토큰 이름. 새 컴포넌트·변형·토큰이면 목록에 넣을 항목(이름·변형·대응 SDUI 노드). 그림을 못 받아도 구현할 수 있게 핵심을 글로.
5. 시험 데이터에 없는 모양을 봤으면 `시험 데이터 보강: <빠진 모양>`.
6. `앱 배포 필요: 예/아니오`.
7. `그림: tf 티켓 <ID> 첨부 sha256:<전체 64자>` — 짧은 해시로는 DV가 `tf fetch`를 못 한다. 그림 위치는 갈래 A면 점검 티켓 자신(`tf attach <그림>`으로 붙인다), B면 decision 티켓(ID는 올릴 때 채운다). GitHub issue에는 HTML을 못 붙인다.
8. 판정 줄 — 하나:
   - 작은 SDUI 수정: `판정: UX 1차 판정 진행 — 작은 SDUI 수정이라 결정 요청 없이 올림(LEADER-79)`
   - 사람 지적: `판정: 사람이 직접 지적한 문제(<점검 티켓 ID>)`
   - 갈래 B: `판정: 사람이 tf에서 진행으로 정함(<decision ID>)`
9. `왜 이 범위인지: …`. 사람 지적이면 그 앞에 원문 맞대기 표(사람 원문 / 명세, 행은 어디서·어떻게 하면·무엇이 된다)를 두고, 다른 행이 있으면 첫 줄 요약 바로 아래에 `요청과 다른 점: …`을 쓴다(UX-50).

## 올리기
1. 겹침 확인: `gh issue list -R vulpeszerda/moonlet --label design --state open`.
2. `gh issue create -R vulpeszerda/moonlet -t "[디자인] <화면>: <한 줄>" --label design --body-file <초안>`.
3. `notes/reviewed.json`의 그 화면 `issues`에 번호를 더한다.
4. 갈래 A면 올린 issue·A인 이유를 done 결과에 적는다(/Leader report는 보내지 않는다). 그 뒤 B 건이 있으면 `design-decision` 스킬.

issue는 create·list·view·comment만 한다.
