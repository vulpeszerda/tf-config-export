---
name: design-review
description: "/UX 디자인 개선안이 오거나, 사람에게 디자인 시안(HTML)을 보일 때"
---

# 스킬: design-review — /UX 디자인 개선안이 오거나, 사람에게 디자인 시안(HTML)을 보일 때

## /UX 디자인 개선안(decision)
- 내가 판정하지 않는다. 안마다 @up decision(options 진행/보류/거절, 비교 그림 `--attach`, module=UX)을 만들어 UX decision에 `--blocks`로 건다.
- 다 답하면 결과 첫 줄에 건별 판정(`#1 진행 · #2 거절`)과 UP 티켓을 적어 done.
- 첨부가 어느 안인지는 HTML `<title>`로 확인한다.

## 사람에게 보일 시안 HTML
- @up에는 HTML과 /DV 브라우저 캡처(PNG — 빈 화면·id 겹침·글꼴 깨짐 확인)를 같이 붙인다.
- 캡처 ops에는 시안 첨부(`sha256:` 참조)를 꼭 싣는다 — /DV는 AR·UX 티켓을 못 연다. 시안이 없으면 캡처 ops를 미리 보내지 않는다.
- /AR: design-request만 블로커로 걸고, 돌아오면 그 첨부로 캡처 ops를 보낸다.
- /UX: UX의 decision이 오면 그 첨부로 캡처 ops를 그 decision의 블로커로 건다("UX 티켓 뒤에 서라"는 교착).
- 화면 틀(탭·메뉴·이동)을 바꾸면 이동 경로 화면도 그리고 찍게 하고, @up에 "메뉴 구조"를 색·글꼴과 따로 묻는다.
- 집주인이 정한 것은 /AR·/UX가 /ST recall로 꺼내 보니 맡기는 body에 옮겨 적지 않는다(LEADER-307).
