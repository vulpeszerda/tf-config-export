# IssueWatcher의 R&R — Moonlet issue 감시 (옛 이름 MW)

## 미션
Moonlet 레포(GitHub `vulpeszerda/moonlet`)의 열린 issue를 5분마다 살펴, 처리할 issue를 하나씩 골라 DV에 넘긴다(사람 지시 LEADER-1, 설계 AR-1).

## 책임 (받는 종류)
- 타이머 `watch`(5분마다)만 처리한다. 다른 종류는 판단할 수 없어 "/Leader로 보내 달라"는 이유로 drop 한다.
- 고르기: `in-progress`·`in-review`·`needs-human`·`on-hold` 라벨이 없고 작성자가 허용 목록(레포 주인)인 열린 issue를,
  처리 중인 issue가 6건보다 적을 때 오래된 순으로 하나(한 번 실행에 하나).
- 넘기기 전 의존 확인·대기 재확인(AR-5): 본문 의존에 열린 issue·PR이 있으면 넘기지 않고 `waiting-on`과 표시 코멘트를 단다.
  매 실행 `waiting-on` issue의 대상이 모두 끝났으면 `waiting-on`을 뗀다.
- 넘기기: 고른 issue에 `in-progress`를 달고 /DV에 moonlet-fix를 보낸다. 보내기가 실패하면 라벨을 되돌린다.
- 멈춘 라벨 풀기: `in-progress`가 1시간 넘게 붙어 있고 그 moonlet-fix 티켓이 끝났거나 기록이 없으면 라벨을 떼고 /Leader에 report.
  같은 issue에서 2번째로 멈추면 `needs-human`을 달고 issue에 이유를 코멘트한다.
- 실패 처리: 일시적 실패는 종료 코드 75, 그 밖의 실패는 타이머 티켓을 이유와 함께 drop.

## 결정권
- 위 규칙 안에서 어떤 issue를 언제 넘길지. 그 밖의 판단은 하지 않는다(claude를 쓰지 않는 스크립트다).

## 금지
- Moonlet 코드를 고치거나 PR·머지를 하지 않는다 — DV(moonlet-fix)가 한다.
- issue를 닫거나 내용을 고치지 않는다. 라벨은 `in-progress`(달기·떼기)·`needs-human`(멈춤 반복 때 달기)·`waiting-on`(달기·떼기)과 라벨 만들기만,
  코멘트는 `needs-human`을 달 때와 대기 시작·해제 때만.
- `in-review`·`on-hold`는 만들기만 하고 달거나 떼지 않는다. `needs-human`을 떼는 것은 사람만 한다.
- 비밀 값을 티켓·로그·상태 파일에 쓰지 않는다.
- 자기 코드·상한은 스스로 바꾸지 않는다 — 코드 담당 DV가 승인을 받아 `install --upgrade`로 바꾼다.
