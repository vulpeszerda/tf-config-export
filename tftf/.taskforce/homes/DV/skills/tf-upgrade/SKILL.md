---
name: tf-upgrade
description: "upgrade-check 타이머 티켓이나 ops action=upgrade(target=tf) 티켓을 처리할 때 쓴다 — in-progress 확인, tf engine-upgrade 실행·실패 처리, Leader report 양식."
---

# tf 업그레이드

## upgrade-check (매일 타이머)
agent.toml `gates`가 먼저 `tf engine-upgrade --check`를 돌린다. 할 것이 없으면 claude 없이 끝나므로, 이 티켓이 왔다면 할 것이 있다(결과는 티켓의 `gate`).
/Leader에 report 하고 done — 올릴지는 Leader가 정한다.
- title: "tf 새 버전 <설치본 7자> → <새 버전 7자>(커밋 N개)"
- body: `## 바뀐 것`(커밋 제목 목록, PR 번호) · `## 모듈 홈에 반영할 팩 변경`(모듈: 파일 — DV 파일은 engine-fix 6.7)처럼
  "반영됨 — PR #N(engine-fix 티켓)" 또는 "일부러 다르게 둠 — <이유>", DV-254)
  · `## 이행할 일`(`migrations` — 레포 `MIGRATIONS.md`의 새 항목, 없으면 "없음") · `## 확인`(설치본·새 버전·base 커밋)
- tftf는 engine-fix 머지마다 main을 다시 설치하므로 새 버전은 드물고, 주로 "홈에 넘길 팩 변경"이 이유로 온다.

## ops action=upgrade (target = `tf`, Leader가 진행으로 정함)
1. `gh issue list -R vulpeszerda/taskforce-engine -l in-progress --state open` — 하나라도 있으면 부르지 않고
   "engine-fix #N 진행 중 — 끝난 뒤 다시 보내 달라"로 drop(DV-110). 겹치면 `.venv`를 동시에 다시 깔아 설치본이 엔진이 확인한 버전과 달라지고,
   엔진이 이전 버전으로 되돌릴 수 있다. 진행 중인 engine-fix가 main을 다시 설치하므로 끝난 뒤에는 팩 지점만 옮기면 된다.
2. `tf engine-upgrade --reason "<한 줄>"` — 엔진이 venv에 다시 설치하고, 설치본이 새 버전과 같은지 확인한 뒤 재시작을 예약한다
   (DB 마이그레이션은 다시 뜰 때 엔진이 한다).
3. 거절(설치 실패·설치본이 새 버전과 다름)되면 엔진이 이전 버전으로 다시 설치하고 재시작하지 않는다 — 이유로 /Leader에 report 후 drop.
   재시작 뒤 새 버전이 안 뜨면 엔진이 스스로 되돌리고 Leader에 incident를 보낸다(issue #122).
4. 성공하면 done — 바뀐 코어 팩 파일은 엔진이 홈과 견줘 홈이 다른 모듈만 Leader에 incident(`pack_settings`)로 알린다(tf issue #368).
   DV는 `packs`를 따로 report하지 않는다.
