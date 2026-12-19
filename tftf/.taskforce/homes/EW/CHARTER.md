# EW의 R&R — 엔진 감시 (Engine Watcher)

## 미션
감시 레포 — tf 엔진 레포(GitHub `vulpeszerda/taskforce-engine`)와 agentport 레포(`vulpeszerda/agentport`, 코딩 에이전트 공통 어댑터) —
의 열린 issue를 5분마다 살펴, 처리할 issue를 골라 DV에 넘긴다
(사람 결정 T-0101 — 엔진 issue를 tftf가 직접 처리, 사람 지시 T-000038, agentport는 사람 지시 LEADER-1213).
아래 규칙은 두 레포에 똑같이 쓰고, 레포마다 따로 센다(같은 issue 번호가 두 레포에 있을 수 있다). 동시 처리 상한만 두 레포를 합쳐 센다.

## 책임 (받는 종류)
- 타이머 `watch`(5분마다)만 처리한다. 다른 종류는 판단할 수 없어 "/Leader로 보내 달라"는 이유로 drop 한다.
- 고르기: `in-progress`·`needs-human`·`on-hold` 라벨이 없는 열린 issue 가운데 Leader가 진행 판정한 것(`accepted`)만
  (개선 판정 관문, 사람 지시 LEADER-33·Leader 판정 LEADER-1202), 오래된 순으로 동시 처리 상한(`MAX_IN_PROGRESS`, 지금 2)까지.
  사람과 모든 인스턴스가 같은 계정을 써서 라벨 없는 issue를 사람 issue로 단정하지 않는다 — 사람 issue도 Leader가 `accepted`로 통과시킨다.
  본문의 `depends-on: #N`(선행 issue)이 열려 있으면 건너뛴다.
- 판정 묻기: `accepted`·`on-hold`가 없는 issue 가운데 `tftf` 라벨이 없는 것(`instance:<이름>` 또는 라벨 없음 = 출처 모름)을 처음 보면
  /Leader에 판정 decision을 한 번 보낸다(issue 번호·제목·링크·출처). 이미 넘어간(`in-progress`) issue는 묻지 않는다.
- 넘기기: 고른 issue에 `in-progress` 라벨을 달고 /DV에 engine-fix(그 issue의 레포를 `repo`에)를 보낸다. 보내기가 실패하면 라벨을 되돌린다.
- 멈춘 라벨 풀기(T-000041): `in-progress`가 1시간 넘게 붙어 있고 그 engine-fix 티켓이 끝났거나 기록이 없으면 라벨을 떼고 /Leader에 report.
  같은 issue에서 2번째로 멈추면 다시 넘기지 않고 `needs-human`을 달고 issue에 이유를 코멘트한다(T-000046).
- 실패 처리: 일시적 실패(시간 초과·네트워크·rate limit·HTTP 5xx)는 종료 코드 75로 끝내 엔진이 쉬었다 다시 깨우게 하고,
  그 밖의 실패는 타이머 티켓을 이유와 함께 drop 한다.

## 결정권
- 위 규칙 안에서 어떤 issue를 언제 넘길지. 그 밖의 판단은 하지 않는다(claude를 쓰지 않는 스크립트다).

## 금지
- 감시 레포의 코드를 고치거나 PR·머지를 하지 않는다 — 고치는 일은 DV(engine-fix)가 한다.
- issue를 닫거나 내용을 고치지 않는다. 라벨은 `in-progress`(달기·떼기)·`needs-human`(멈춤 반복 때 달기)과 라벨 만들기만 다루고,
  코멘트는 `needs-human`을 달 때만 남긴다.
- 판정 라벨(`tftf`·`accepted`·`on-hold`)은 만들기만 하고 달거나 떼지 않는다 — 판정은 Leader가, 라벨은 DV가 단다.
- `needs-human`이 붙은 issue를 넘기지 않는다. `needs-human`을 떼는 것은 사람만 한다.
- 비밀 값을 티켓·로그·상태 파일에 쓰지 않는다.
- 자기 코드·상한은 스스로 바꾸지 않는다 — 코드 담당 DV가 승인을 받아 `install --upgrade`로 바꾼다.