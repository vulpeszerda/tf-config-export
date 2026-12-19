# EW — 엔진 감시 (Engine Watcher)

감시 레포(`ew.py`의 `REPOS` — tf 엔진 레포 `vulpeszerda/taskforce-engine`와 agentport 레포 `vulpeszerda/agentport`)에
열린 issue를 5분마다 확인해, 처리할 issue를 DV(구축·운영 모듈)에 넘긴다.
동시에 처리하는 issue는 두 레포를 합쳐 최대 `MAX_IN_PROGRESS`개(지금 2)다 — DV `[run] concurrency`와 맞추기 위해서다.
근거: 사람 결정 T-0101(엔진 issue를 플랫폼이 직접 처리), 사람 지시 T-000038, 설치 티켓 T-000039, 병렬 처리 LEADER-4·DV-6,
agentport 추가는 사람 지시 LEADER-1213.

## 두 레포를 어떻게 나눠 세나
- 아래 1~4는 레포마다 한다(라벨 만들기·판정 묻기·멈춤 풀기·선행 issue는 같은 레포 안에서만).
- 이름·`state.json` 키: tf 레포는 `#N`·`"N"`(옛 기록 그대로), agentport는 `agentport#N`·`"agentport#N"`.
- engine-fix data의 `repo`에 그 issue의 레포를 넣는다. 판정 요청 decision의 target도 `#N` 또는 `agentport#N`이다.

## 어떻게 도나
- claude를 쓰지 않는 파이썬 스크립트(`ew.py`)다. issue가 없어도 5분마다 깨므로, 에이전트를 쓰면 비용이 너무 커서다.
- 타이머 `watch`(cron `*/5 * * * *`)가 울리면:
  1. 레포에 `in-progress`·`needs-human`·`tftf`·`accepted`·`on-hold` 라벨이 없으면 만든다.
  2. 열린 issue 중 `in-progress` 라벨이 붙은 것이 `MAX_IN_PROGRESS`개 이상이면 새로 넘기지 않는다.
  3. 자리(상한 − 처리 중 수)가 남으면 넘길 수 있는 issue를 오래된 순으로 남은 자리만큼 골라
     `in-progress`를 달고, `/DV`에 `engine-fix`(data: `issue` 번호 · `repo` · `title` · `url`)를 보낸다. 보내기가 실패하면 라벨을 되돌린다.
     - **넘길 수 있는 issue**(개선 판정 관문, 사람 지시 LEADER-33·층 규칙 3절·LEADER-1202): `in-progress`·`needs-human`·`on-hold` 라벨이 없고
       Leader가 진행 판정한 것(`accepted`)인 것. 라벨은 DV가 Leader 판정대로 단다.
       사람과 모든 인스턴스가 같은 계정(`vulpeszerda`)을 써서, 라벨 없는 issue를 사람 issue로 단정하지 않는다.
     - **판정 묻기**: `accepted`·`on-hold`·`needs-human`·`in-progress`가 없고 `tftf` 라벨도 없는 issue
       (다른 인스턴스의 `instance:<이름>` 또는 라벨 없음 = 출처 모름)를 처음 보면 `/Leader`에 decision(issue 번호·제목·링크·출처)을 한 번 보내고
       `state.json`의 `asked`에 남긴다. 그 감시는 묻기까지만 하고 고르기는 다음 감시에 한다. issue가 닫히면 기록을 지운다.
     - **의존(선행 issue)**: 본문에 `depends-on: #N`(또는 `선행: #N`) 줄이 있고 #N이 아직 열려 있으면 건너뛴다.
       한 줄에 여러 번호를 써도 된다(`depends-on: #45, #46`). #N이 닫히면 다음 감시에 고른다.
  4. 고를 issue가 없으면 그냥 끝낸다.
- **상한 바꾸기**: `ew.py`의 `MAX_IN_PROGRESS` 한 값만 바꾸고 DV가 `tf install builds/EW --upgrade --approval <승인>`으로 반영한다.
  DV의 `module.toml [run] concurrency`도 같은 값으로 맞춘다(작으면 넘긴 티켓이 DV 앞에서 줄 선다).
- 보낸 티켓 ID는 홈의 `state.json`(issue 키 → 티켓 ID)에 남긴다.
- **멈춘 라벨 풀기**(사람 보완 요구, T-000041): 2에서 `in-progress`가 붙은 issue가 있을 때,
  그 라벨이 붙은 시각(issue 이벤트의 `labeled`)이 1시간을 넘었고 그 issue로 보낸 engine-fix 티켓이
  끝났거나(done·drop·cancel) 기록이 없으면, DV가 처리 중 멈춘 것으로 보고
  라벨을 떼고 `/Leader`에 report(summary에 issue 번호·멈춰 있던 시간)를 보낸다.
  그 issue는 다음 감시(5분 뒤)에 다시 골라진다. 되풀이되면 Leader가 `needs-human`을 달아 멈춘다.
- `in-progress` 라벨은 DV가 처리를 마치면 뗀다. 사람 판단이 필요하면 DV가 `needs-human`으로 바꾼다 — EW는 그 issue를 다시 고르지 않는다.

## 실패하면
- **일시적 실패**(DV-11): gh가 시간 초과(120초)이거나, 에러 메시지가 네트워크 끊김·timeout·rate limit(API 한도)·HTTP 5xx로 보이면
  타이머 티켓을 drop 하지 않고 종료 코드 75로 끝낸다. 엔진이 티켓을 todo로 돌리고, 실패로 세지 않은 채
  EW를 1분부터 최대 30분까지 쉬게 했다가 다시 깨운다(엔진 issue #48).
  rate limit이면 `gh api rate_limit`로 한도가 풀리는 시각을 보고 실행 요약에 `retry_after`(초)를 넣는다 — 엔진이 그만큼 쉰다.
- **영구 실패**(권한·잘못된 요청 등 그 밖의 gh 실패, 티켓 API 실패): 그 타이머 티켓을 이유와 함께 drop 하고 종료 코드 1로 끝낸다.
  연속 2회 실패하면 엔진이 EW를 멈추고 Leader에 incident를 보낸다.

## 받는 것
- 타이머 `watch`만 처리한다. 다른 종류(`improve` 등)는 판단할 수 없어서 "/Leader로 보내 달라"는 이유로 drop 한다.
