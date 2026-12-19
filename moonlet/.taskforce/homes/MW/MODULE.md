# MW — Moonlet issue 감시 (Moonlet Watcher)

Moonlet 레포(GitHub `vulpeszerda/moonlet`)에 열린 issue를 5분마다 확인해, 처리할 issue를 DV(구축·운영 모듈)에 넘긴다.
동시에 처리하는 issue는 최대 `MAX_IN_PROGRESS`개(지금 1)다.
근거: 사람 지시 LEADER-1, 설계 AR-1, 사람 승인 UP-1, 설치 티켓 DV-3. tftf EW(`ew.py`)를 옮기고 판정 관문·선행 issue 기능은 뺐다.

## 어떻게 도나
- claude를 쓰지 않는 파이썬 스크립트(`mw.py`)다. issue가 없어도 5분마다 깨므로, 에이전트를 쓰면 비용이 너무 커서다.
- 타이머 `watch`(cron `*/5 * * * *`)가 울리면:
  1. 레포에 `in-progress`·`in-review`·`needs-human`·`on-hold` 라벨이 없으면 만든다.
  2. 열린 issue 중 `in-progress` 라벨이 붙은 것이 `MAX_IN_PROGRESS`개 이상이면 새로 넘기지 않는다.
  3. 자리가 남으면 넘길 수 있는 issue를 오래된 순으로 남은 자리만큼 골라
     `in-progress`를 달고, `/DV`에 `moonlet-fix`(body: `issue` 번호 · `title` · `url`)를 보낸다. 보내기가 실패하면 라벨을 되돌린다.
     - **넘길 수 있는 issue**: `in-progress`·`in-review`·`needs-human`·`on-hold` 라벨이 없고, 작성자가 `AUTHORS`(지금 `vulpeszerda`) 안인 것.
  4. 고를 issue가 없으면 그냥 끝낸다.
- 라벨 뜻: `in-progress` 처리 중(MW가 달고, DV가 끝나면 뗀다) · `in-review` PR을 열고 사람 머지를 기다림(DV가 단다)
  · `needs-human` 사람 판단 필요(DV·MW가 달고 사람이 뗀다) · `on-hold` 집지 말 것(사람이 단다).
- **상한·작성자 바꾸기**: `mw.py`의 `MAX_IN_PROGRESS`·`AUTHORS` 값만 바꾸고 DV가 `tf install builds/MW --upgrade --approval <승인>`으로 반영한다.
  상한은 DV의 `module.toml [run] concurrency`와 맞춘다.
- 보낸 티켓 ID는 홈의 `state.json`(issue 번호 → 티켓 ID)에 남긴다.
- **멈춘 라벨 풀기**: `in-progress`가 붙은 시각(issue 이벤트의 `labeled`)이 1시간을 넘었고 그 issue로 보낸 moonlet-fix 티켓이
  끝났거나(done·drop·cancel) 기록이 없으면, DV가 처리 중 멈춘 것으로 보고 라벨을 떼고 `/Leader`에 report 한다.
  그 issue는 다음 감시에 다시 골라진다. 같은 issue에서 2번째로 멈추면 `needs-human`을 달고 코멘트한다.

## 실패하면
- **일시적 실패**: gh가 시간 초과(120초)이거나, 에러 메시지가 네트워크 끊김·timeout·rate limit·HTTP 5xx로 보이면
  타이머 티켓을 drop 하지 않고 종료 코드 75로 끝낸다. 엔진이 실패로 세지 않고 쉬었다가 다시 깨운다.
  rate limit이면 `gh api rate_limit`로 풀리는 시각을 보고 실행 요약에 `retry_after`(초)를 넣는다.
- **영구 실패**(권한·잘못된 요청 등): 타이머 티켓을 이유와 함께 drop 하고 종료 코드 1로 끝낸다.
  연속 2회 실패하면 엔진이 MW를 멈추고 Leader에 incident를 보낸다.

## 받는 것
- 타이머 `watch`만 처리한다. 다른 종류(`improve` 등)는 "/Leader로 보내 달라"는 이유로 drop 한다.
