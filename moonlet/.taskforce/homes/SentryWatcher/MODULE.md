# SentryWatcher — Moonlet Sentry 감시

Moonlet 앱·서버의 크래시·에러가 Sentry(크래시·에러를 모으는 서비스)에 쌓이면, 매시 보고 고칠 일을 Moonlet GitHub issue로 옮긴다.
그 뒤는 지금 있는 IssueWatcher → /DV moonlet-fix 흐름이 맡는다.
근거: 지시 LEADER-905, 설계 AR-49(AR 홈 `designs/AR-49-sentry-watcher.md`), 줄인 안 AU-57, 사람 승인 UP-268, 설치 티켓 DV-1165.

## 어떻게 도나
- claude를 쓰지 않는 파이썬 스크립트(`sentry_watcher.py`)다. 기준값은 스크립트 머리의 상수다.
- 타이머 `watch`(매시 20분):
  1. 토큰을 비밀 저장소에서 받는다(못 받으면 종료 코드 75).
  2. **연결표**: 라벨 `sentry` issue(닫힌 것 포함) 본문의 `<!-- moonlet-tf:sentry <ID> -->`로 Sentry 이슈 ↔ issue. 상태 파일이 없어도 이것으로 되살아난다.
  3. **상태 맞추기**: 닫힌 issue 중 `state.json` `synced`에 그 `closedAt`이 없는 것 → Sentry `PUT organizations/stellaforge/issues/<id>/`.
     completed·duplicate → resolved(다음 release에서, release가 없으면 그냥 resolved) · not planned → ignored(archived_until_escalating).
  4. **조회**: `environment=production`, `is:unresolved lastSeen:-24h`, 14일(하루 칸)·24시간(시간 칸) 두 번. 4개 프로젝트만 남긴다.
  5. **분류**(위가 먼저): 회귀(`substatus=regressed` 또는 연결 issue가 닫힌 뒤 다시 남) · 새(연결 없음 + firstSeen 25시간 안) ·
     급증(24시간 ≥ 20 그리고 ≥ 3 × max(1, 그 앞 7일 하루 평균)).
  6. **issue**: 연결 issue가 열려 있으면 급증일 때만 하루 한 번 코멘트 · 닫혀 있으면 다시 열고 코멘트 · 없으면 새로 만든다(실행당 5건, 나머지는 대기).
  7. **급함**: 서버 = 최근 1시간 ≥ 30건, 또는 새·회귀 + 처리 안 된 예외로 ≥ 5건 · 앱 = 새·회귀 + 처리 안 된 크래시 +
     `contexts.app.app_start_time`에서 15초 안(시작 시각이 없으면 최근 1시간에 났고 사용자 2명 이상). /Leader에 보통 report, `urgent_sent`로 한 번만.
     "최근 1시간"은 시간 칸 마지막 둘(지난 시각 칸 + 지금 칸)이다.
  8. **한도**: Sentry `customers/stellaforge/`의 `billingPeriodStart`부터 지금까지 accepted error 합(stats_v2, `org:read` 필요). 80% 넘으면 주기마다 한 번 report.
- 타이머 `daily`(08:40): watch 한 번 + 지난 24시간 기록(`state.json` `log`)으로 요약 → /Leader에 fyi report.
  0건이면 보내지 않고 done 결과에만 남긴다(`… · 0건이라 요약 생략`). 0건 = 24시간 새·회귀·급증·만든·다시 연·넘긴 issue 0 · 대기 0 · 급함 0 ·
  한도를 알고(모름이 아님) 80% 미만. 하나라도 아니면 예전처럼 보낸다(DV-1255, LEADER-946).
- issue 작성자는 이 맥의 gh 계정(`vulpeszerda`, IssueWatcher `AUTHORS`)이라 IssueWatcher가 그대로 집는다.

## 시험 한 바퀴
- DV가 `python3 sentry_watcher.py --environment dev`로 직접 돌린다(받는 종류 없음). 티켓을 꺼내지 않고 그 environment로 daily 한 번.
  issue 제목 앞 `[시험]`, 본문에 "시험 에러다 — not planned로 닫아 달라", 상태 파일 `state-dev.json`.

## 실패하면
- 일시적 실패(비밀 저장소·네트워크·HTTP 5xx·429·gh 일시 실패): 티켓을 잡은 채 종료 코드 75. 엔진이 쉬었다 다시 깨운다.
- 영구 실패(권한·잘못된 요청 등): 타이머 티켓을 이유와 함께 drop, 종료 코드 1. 연속 2회면 엔진이 멈추고 Leader에 incident.
