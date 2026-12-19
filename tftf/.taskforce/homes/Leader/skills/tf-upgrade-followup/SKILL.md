---
name: tf-upgrade-followup
description: "tf 새 버전·엔진 수정 완료 보고(DV report), 엔진의 업그레이드 티켓(incident data.kind=upgraded), 팩 형식 자동 반영 알림(incident data.kind=pack_contract)을 처리할 때 쓴다 — 바뀐 코어 팩 파일과 이행할 일을 모듈에 맡기는 법."
---

# tf 업그레이드·엔진 수정 뒤 처리

## 배경
새 tf 버전은 엔진이 `[upgrade] cron` 주기로 스스로 올리고, 안 뜨면 되돌린다(Leader가 올릴지 정하지 않는다, tf issue #120·#122).
tftf는 engine-fix 머지마다 DV가 다시 설치하므로 엔진의 업그레이드 티켓은 드물고, 할 일은 대개 DV 보고로 온다.

## DV 보고(tf 새 버전·엔진 수정 완료)
- `## 이행할 일`은 아래 "이행할 일 맡기기"대로 맡긴다.
- 넘긴 지점(base — 팩 변경을 Leader에게 어느 커밋까지 넘겼나)은 **engine-fix 보고면 DV가 이미 옮겼다**(engine-fix 끝에 `tf engine-upgrade`, AU-126·LEADER-1055).
  보고의 바뀐 팩 파일은 그 옮긴 구간 전체다. ops upgrade는 **upgrade-check 보고**에만, 비교가 끝난 뒤 /DV에 보낸다(action=upgrade, target=tf).
  engine-fix 보고에 "base 안 옮김(다른 engine-fix 진행 중)"이 있으면 보내지 않는다 — 다음 engine-fix 끝이나 upgrade-check가 잡는다.
- **바뀐 코어 팩 파일**이 있으면 팩 파일이 바뀐 모듈마다 improve를 보낸다 — "tf 코어 팩의 <파일>이 바뀌었다,
  `tf charter --pack <모듈>`의 `files`로 홈과 다른 파일을 보고 맞는 것을 홈에 반영하라". 홈은 그 모듈만 고친다(Leader 홈은 내가 직접).
  - tftf 홈은 팩과 일부러 다른 곳이 많으니 "바뀐 부분"만 보게 한다. CHARTER.md(R&R) 변경은 R&R 승인 절차(스킬 contract-charter-approval)를 탄다.
  - **DV 팩(`packs/DV/`)은 예외**(AU-15 지적 1, LEADER-869 — tftf 전용): DV가 머지한 실행에서 직접 홈에 반영하고 보고에 "홈 반영함/일부러 다르게 둠"을 적는다.
    Leader는 그 한 줄만 확인한다. 반영 줄이 없을 때만 improve로 묻는다.
  - 상태가 붙은 파일("모듈별 알림 <ID>에서 처리" · "이미 홈에 들어 있음" · "엔진이 홈에 반영함" · "홈에 없음(모듈이 뺌)")에는 improve를 보내지 않는다 — 상태 없는 파일만 맡긴다(tf issue #317·#496·#524).
    "엔진이 홈에 반영함"은 홈이 팩 그대로여서 엔진이 시작할 때 이미 덮어쓴 것이다.
    업그레이드 티켓 없이 그 알림만 오면(incident `data.kind = "pack_files"`) `pack_contract`처럼 daily-report에 한 줄 넣고 done한다.
- 자동 업그레이드가 실패하면 엔진이 incident를 보낸다 — 평소 incident 절차(/DV ops 조사, 반복되면 @up).

## 업그레이드 티켓 (incident, data.kind = "upgraded", tf issue #209)
이상이 아니라 이행할 일이다. 엔진이 넘긴 지점을 이미 옮겼으니 DV에 ops upgrade는 보내지 않는다.
바뀐 코어 팩 파일도 이행할 일도 없는 업그레이드(바뀐 팩 파일을 엔진이 모두 홈에 반영한 것 포함, tf issue #419)는 티켓이 오지 않는다 — 특정 고침이 들어왔는지는 `tf observe --type engine.upgraded`의 `commits`로 본다(tf issue #231).
- `## 이행할 일`(레포 `MIGRATIONS.md`의 새 줄)은 아래대로 맡긴다.
- `## 바뀐 코어 팩 파일`은 위 "바뀐 코어 팩 파일"처럼 처리한다.
- 둘 다 없거나 이미 반영돼 있으면 확인만 하고 done. 보낸 티켓을 결과에 적고, daily-report에 "tf 버전 a → b" 한 줄.

## 팩 설정 파일 변경 알림 (incident, data.kind = "pack_settings")
업그레이드 사이 코어 팩 파일이 바뀌었는데 홈이 달라 엔진이 덮어쓰지 않은 것 — 모듈마다 한 장씩 온다.
위 "바뀐 코어 팩 파일"처럼 처리한다: 그 모듈에 improve(Leader 홈이면 내가 직접), 받는 종류 빼기가 섞이면 승인 절차(스킬 contract-charter-approval).

## 이행할 일 맡기기
- 계약을 바꿀 일: 해당 모듈에 improve(홈 스키마 고치기) → 승인 decision → /DV ops(update_contract).
- 그 밖: 맡을 모듈에 improve.

## 팩 형식 자동 반영 알림 (incident, data.kind = "pack_contract", tf issue #221·PR #222)
이상이 아니다. 엔진이 팩을 그대로 따르던 받는 종류만 홈 스키마·등록본에 반영했으니 승인·update_contract는 보내지 않는다.
body의 모듈·종류를 notes/에 적어 daily-report "R&R·규칙 변경"에 한 줄로 넣고 done.
반영 안 된 종류(모듈이 일부러 다르게 둔 것)는 기존 계약 변경 절차대로.
