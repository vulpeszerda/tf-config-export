# IssueWatcher — Moonlet issue 감시 (옛 이름 MW)

Moonlet 레포(GitHub `vulpeszerda/moonlet`)에 열린 issue를 5분마다 확인해, 처리할 issue를 DV(구축·운영 모듈)에 넘긴다.
동시에 처리하는 issue는 최대 `MAX_IN_PROGRESS`개(지금 6 — DV 개발 자리 6과 맞춤, LEADER-478·DV-440)다.
근거: 사람 지시 LEADER-1, 설계 AR-1, 사람 승인 UP-1, 설치 티켓 DV-3, 이름 변경 DV-7·DV-10(승인 LEADER-11, 이름은 UP-7 기각 뒤 IssueWatcher로). tftf EW(`ew.py`)를 옮기고 판정 관문은 뺐다. 의존 확인·자동 재개는 설계 AR-5(승인 LEADER-62, 설치 DV-55)로 더했다.

## 어떻게 도나
- claude를 쓰지 않는 파이썬 스크립트(`issue_watcher.py`)다. issue가 없어도 5분마다 깨므로, 에이전트를 쓰면 비용이 너무 커서다.
- 타이머 `watch`(cron `*/5 * * * *`)가 울리면:
  1. 레포에 `in-progress`·`in-review`·`needs-human`·`on-hold`·`waiting-on` 라벨이 없으면 만든다.
  2. **대기 재확인**(자리와 상관없이): `waiting-on` issue마다 아래 표시 코멘트의 대상을 `gh api repos/<owner>/<repo>/issues/<N>`로 본다.
     모두 닫혔으면(머지된 PR도 closed다) `waiting-on`을 떼고 "기다리던 <대상>이 끝나 다시 처리 대상으로 돌려요"라고 코멘트한다.
     표시 코멘트가 없으면(사람이 손으로 단 라벨) 건드리지 않는다. 뗀 issue는 다음 감시에 골라진다.
  3. 열린 issue 중 `in-progress` 라벨이 붙은 것이 `MAX_IN_PROGRESS`개 이상이면 새로 넘기지 않는다.
  4. 자리가 남으면 넘길 수 있는 issue를 오래된 순으로 보며, **넘기기 전 의존을 확인**한다.
     - 본문 의존 중 열린 것이 있으면 `waiting-on`과 표시 코멘트를 달고 다음 후보로 넘어간다.
     - 열린 의존이 없으면 `in-progress`를 달고, `/DV`에 `moonlet-fix`(body: `issue` 번호 · `title` · `url`)를 보낸다. 보내기가 실패하면 라벨을 되돌린다.
     - 한 번 실행에 하나만 넘기고 멈춘다. 자리가 더 남으면 다음 감시(5분 뒤)에 넘긴다.
     - **넘길 수 있는 issue**: `in-progress`·`in-review`·`needs-human`·`on-hold`·`waiting-on` 라벨이 없고, 작성자가 `AUTHORS`(지금 `vulpeszerda`) 안인 것.
  5. 고를 issue가 없으면 그냥 끝낸다.
- 라벨 뜻: `in-progress` 처리 중(IssueWatcher가 달고, DV가 끝나면 뗀다) · `in-review` PR을 열고 사람 머지를 기다림(DV가 단다)
  · `needs-human` 사람 판단 필요(DV·IssueWatcher가 달고 사람이 뗀다) · `on-hold` 집지 말 것(사람이 단다)
  · `waiting-on` 다른 issue·PR을 기다림(IssueWatcher·DV가 달고, 대상이 끝나면 IssueWatcher가 뗀다).

## 의존(설계 AR-5, 승인 LEADER-62)
- **본문에서 의존을 찾는 곳은 두 군데뿐**이다. 다른 곳의 `#N`은 참고 언급으로 보고 무시한다. 코드 블록 안은 보지 않는다.
  1. 의존 줄: 줄 맨 앞이 `depends-on:` · `선행:` · `의존:`(대소문자 무시). 예: `depends-on: #45, vulpeszerda/taskforce-engine#131`
  2. 의존 절: 제목이 `의존`·`선행`·`depends on`·`dependencies`로 시작하는 마크다운 제목 아래, 다음 제목 전까지.
- 참조 꼴: `#N`(같은 레포) · `owner/repo#N` · `https://github.com/owner/repo/issues/N` · `…/pull/N`. 자기 자신은 뺀다.
- 대상을 못 보면(404·403) 의존에서 빼고 실행 결과에 "확인 못 한 의존 X 무시"를 남긴다. 닫힌 issue·머지되거나 닫힌 PR은 끝난 것이다.
- **표시 코멘트**: `waiting-on`을 달 때 사람이 읽는 글과 함께 `<!-- moonlet-tf:waiting-on owner/repo#N ... -->` 한 줄을 남긴다.
  재확인은 작성자가 `AUTHORS`인 가장 최근 표시 코멘트만 읽는다(남의 코멘트가 대기를 조작하지 못하게). 본문은 고치지 않는다.
- 기다림에 시간 제한은 없다. 기다릴 필요가 없으면 사람이 본문 의존 줄을 지우고 `waiting-on`을 떼면 된다.
- **상한·작성자 바꾸기**: `issue_watcher.py`의 `MAX_IN_PROGRESS`·`AUTHORS` 값만 바꾸고 DV가 `tf install builds/IssueWatcher --upgrade --approval <승인>`으로 반영한다.
  상한은 DV의 `module.toml [run] concurrency`와 맞춘다.
- 보낸 티켓 ID는 홈의 `state.json`(issue 번호 → 티켓 ID)에 남긴다.
- **멈춘 라벨 풀기**: `in-progress`가 붙은 시각(issue 이벤트의 `labeled`)이 1시간을 넘었고 그 issue로 보낸 moonlet-fix 티켓이
  끝났거나(done·drop·cancel) 기록이 없으면, DV가 처리 중 멈춘 것으로 보고 라벨을 떼고 `/Leader`에 report 한다.
  본문에 `<!-- moonlet-tf:ticket <ID> -->`가 있으면(DV가 ops 안에서 올리고 고치는 issue) 그 티켓이 안 끝났을 때도 처리 중으로 본다(DV-182).
  엔진은 남의 티켓(Leader가 DV에 보낸 ops 등)을 IssueWatcher에게 보여 주지 않는다 — "볼 수 없어요"면 안 끝난 것으로 본다(DV-232).
  그래서 그 티켓이 issue를 닫지 못하고 끝나면 DV가 라벨을 직접 정리한다(DV moonlet-fix 스킬).
  그 issue는 다음 감시에 다시 골라진다. 같은 issue에서 2번째로 멈추면 `needs-human`을 달고 코멘트한다.

## 실패하면
- **일시적 실패**: gh가 시간 초과(120초)이거나, 에러 메시지가 네트워크 끊김·timeout·rate limit·HTTP 5xx로 보이면
  타이머 티켓을 drop 하지 않고 종료 코드 75로 끝낸다. 엔진이 실패로 세지 않고 쉬었다가 다시 깨운다.
  rate limit이면 `gh api rate_limit`로 풀리는 시각을 보고 실행 요약에 `retry_after`(초)를 넣는다.
- **영구 실패**(권한·잘못된 요청 등): 타이머 티켓을 이유와 함께 drop 하고 종료 코드 1로 끝낸다.
  연속 2회 실패하면 엔진이 IssueWatcher를 멈추고 Leader에 incident를 보낸다.

## 받는 것
- 타이머 `watch`만 처리한다. 다른 종류(`improve` 등)는 "/Leader로 보내 달라"는 이유로 drop 한다.
