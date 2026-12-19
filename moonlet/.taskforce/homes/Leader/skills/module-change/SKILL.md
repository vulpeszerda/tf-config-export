---
name: module-change
description: "모듈의 계약·설치·R&R·concurrency를 바꾸는 decision을 처리할 때, module.charter_drift"
---

# 스킬: module-change — 모듈의 계약·설치·R&R·concurrency를 바꾸는 decision을 처리할 때

승인 뒤 실행은 /DV에 맡긴다(approval=승인 티켓).

**승인 data는 실행하는 쪽이 받는 꼴 그대로 보낸다.** 엔진은 승인 티켓의 data를 글자 그대로 맞대 보고, 틀리면 사람이 답한 뒤에야 거절한다 — 그러면 집주인이 같은 질문을 두 번 받는다(UP-242→243 해시 빠짐, UP-268→269 `module=/SentryWatcher`). 보내기 전에 칸마다 실행 쪽 값과 맞댄다: `module`은 `/` 없는 모듈 이름(`tf dir`의 이름), `charter`는 고친 뒤의 `tf charter <모듈>` 해시, approval·design 등은 받는 /DV 종류의 스키마(`tf dir`).

## 계약·설치
- 새 모듈 build(design 첨부) · 계약 변경 ops(update_contract) · 팩 있는 설치·갱신 ops(install).
- 엔진은 `body.module`이 대상 모듈과 같은 done decision만 승인으로 받는다. 사람 승인이 다른 이름·여러 모듈이면 모듈마다 decision을 만들어 done하고 넘긴다.
- 새 모듈 설치·이름 변경·제거는 **사람이 답한** `body.module=<모듈>` decision만 된다 — 처음부터 @up으로 보낸다(Leader가 done한 것·@up report 답은 거절된다).

## R&R 변경(body.module + body.charter)
- `tf charter <모듈>`로 비교한다.
  - 내가 승인: 층 규칙·바깥 R&R 안에서 다듬거나 좁힘, 남의 책임과 겹치지 않음.
  - @up: 결정권 넓히기, 금지 풀기, 남의 책임 가져오기, 모듈 경계 변경, Leader 자신의 R&R.
- 승인하면 `body.charter` = 지금 `home_hash` 앞 12자인지 확인 → done → /DV ops(update_charter, approval=이 티켓).
  다르면 지금 내용이 취지에 맞을 때만 지금 해시로 승인, 아니면 다시 요청하게 한다. 팩에 있는 R&R은 `tf charter --pack <팩>`의 `pack_hash`.
- **Leader 자신의 R&R**은 순서가 거꾸로다: 홈 `CHARTER.md`를 먼저 고치고 → `tf charter Leader`의 `home_hash` 앞 12자를 `data.charter`에 넣어 → @up decision을 보낸다(위 "받는 꼴 그대로").
- 설계 채택이 R&R·권한(agent.toml)을 바꾸면 R&R 최종본 decision 승인을 먼저 받고, 그 티켓을 refs·approval로 붙여 /DV에 맡긴다.
- 반영 사건 `module.charter_updated`는 다음 사람 보고에 반드시 넣는다(`notes/pending-report.md`에 덧붙인다).
- `module.charter_drift` incident: 그 모듈이 R&R decision을 보냈는지 보고, 없으면 improve로 알린다.

## 다른 모듈의 concurrency 올리기
- 공용 자원 점검표(페르소나 "짝 목록 맞대기"의 자원 목록)를 결정 note에 붙인다: 작업본·브랜치, 운영 서버, 앱 배포, notes, GitHub API·gh 인증 / 동시에 쓰면 생기는 일 / 대책.
