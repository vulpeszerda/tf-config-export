---
name: engine-issue
description: "engine-issue 티켓으로 tf 레포에 issue를 올릴 때, 또는 그 판정 decision이 풀려 티켓이 다시 왔을 때 쓴다 — 라벨, Leader 판정 요청 양식, 판정별 라벨·코멘트·닫기, depends-on 표시."
---

# engine-issue (tf 레포에 issue 등록 + 판정 관문)

R = `vulpeszerda/taskforce-engine`. 고치는 일은 여기서 하지 않는다 — /EW가 `tftf` + `accepted` issue를 골라 engine-fix로 다시 넘긴다.

## 등록
먼저 `tf show <티켓>`의 progress·notes·log와 `gh issue list -R R --state all --search "<핵심어>"`로 이미 올린 issue가 있는지 본다 —
fyi로 함께 온 티켓은 앞선 실행 기록이 프롬프트에 안 보여, 한 번 올린 것을 또 올렸다(#399·#400, LEADER-1168).
- **이미 있는 기능·원칙도 본다**(DV-555 — #72는 있는 기능을, #500은 있는 `[[hooks]]`를 못 보고 INTERFACE 원칙과 부딪혀 판정·사람 질문을 한 번씩 더 거쳤다):
  `work/taskforce-engine/docs/INTERFACE.md`(0절 원칙·1절 주소 표)와 `docs/ENGINE.md`를 핵심어로 Grep 해, 안이 원칙을 바꾸는지,
  이미 있는 확장 지점(`[[hooks]]`·`[gates]`·`[[timers]]`·`tf` 명령)으로 되는지 본다. 원칙을 바꾸면 issue 본문과 판정 요청에 그 줄을 적고,
  기존 기능으로 되는 안을 선택지에 넣는다.
- **같은 파일이면 묶는다**(DV-502 — 같은 팩 파일 몇 줄짜리 #470·#472가 사슬 두 개로 돌아 하루 비용 27%): 고칠 파일 경로로
  `gh issue list -R R --state open --label tftf --search "<파일 경로>"`를 본다. `in-progress`가 아닌 issue가 같은 파일을 고치면 새로 만들지 않고 거기에 더한다 —
  본문 끝에 `## 추가 범위 (tftf.<티켓>)` 단락을 `gh issue edit -b`로 붙인다. 그 issue가 이미 `accepted`이고 이 요청에 판정이 없으면
  `accepted`를 떼고(EW가 판정 전 범위로 가져가지 않게) 아래 판정 관문을 그 issue 번호로 밟는다. 진행이면 다시 붙인다.
  `in-progress`면 새 issue로 만들고 `depends-on: #N`을 단다(구현 중인 PR 범위는 바꾸지 않는다).
`gh issue create -R R -t "<title>" -b "<body + 근거>" -l tftf -l instance:tftf` — 본문은 배경 → 문제 → 근거(data.evidence) 순서.
  `instance:<이름>`은 사람 issue와 인스턴스 issue를 가르는 표시다(tf issue #430, 코어 팩 DV와 같음).
- **의존 표시**: 다른 열린 issue가 먼저 끝나야 하면 본문에 `depends-on: #N` 줄(여러 개면 `depends-on: #45, #46`).
  EW는 #N이 열려 있는 동안 이 issue를 넘기지 않는다 — 동시 처리 때 순서를 지키는 유일한 표시다.

## 판정 관문 (층 규칙 3절, 사람 지시 LEADER-33)
- 이미 판정된 issue는 다시 묻지 않는다 — `-l tftf -l accepted`로 만들고 done:
  - 사람이 직접 요청한 것(요청 티켓 body·trace에 사람 지시에서 왔다고 적힌 것).
  - /Leader가 보낸 티켓 body에 `Leader 판정: 진행` 줄이 있는 것(AU-131). 범위가 적혀 있으면 issue 본문에 그대로 옮긴다.
- 그 밖에는 만든 뒤 결정 요청을 블로커로 걸고 실행을 끝낸다:
  `tf send /Leader decision --title "tf issue #N 판정 요청(진행/보류/거절) — <issue 한 줄 요약>" --body-file <글> --data '{"question":"tf issue #N 판정(진행/보류/거절)","recommendation":"<DV 추천과 범위>","reasons":"<3절 기준: 근시일 문제·근본 개선인가, 미리 만들어 두기·두 번째 방법은 아닌가>"}' --blocks <이 티켓>`
  body는 배경(issue가 무슨 문제인지) → 선택지 → 추천과 근거, 맨 끝 `## 확인`에 issue 링크.

## 다시 왔을 때 (log의 blocker_resolved 결과 첫 줄대로)
코멘트 첫 줄은 "tftf Leader 판정: … (층 규칙 3절)".
- 진행 → `gh issue edit <N> -R R --add-label accepted` + 코멘트(범위가 좁혀졌으면 그 범위)
- 보류 → `--add-label on-hold` + 코멘트(다시 볼 조건)
- 거절 → 코멘트(이유) 뒤 `gh issue close <N> -R R --reason "not planned"`
그다음 issue 링크와 판정을 결과로 done.
