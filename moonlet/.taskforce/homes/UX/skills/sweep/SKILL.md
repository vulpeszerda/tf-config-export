---
name: sweep
description: "타이머 sweep에서 화면 하나를 고를 때, 사람이 먼저 찾은 문제(놓침)를 기록할 때"
---

# 스킬: sweep — 타이머 점검에서 화면 하나 고르기, 놓침 기록하기

타이머 sweep 실행에서, 그리고 사람이 UX보다 먼저 화면 문제를 찾은 소식(improve·screen-review·Leader 보고)을 받았을 때 읽는다.
화면을 고른 뒤 점검은 `ui-snapshot` 스킬로 한다.

## 1. 쌓임 확인
`notes/pending.json`의 항목마다 `tf show <decision ID>`로 아직 열렸는지 보고, 끝난 것은 지운다. 남은 개선안 수를 더해 **3건 이상**이면 이번 점검의 갈래 B 건은 보류(다시 볼 조건 "pending.json 합이 3건 아래로 내려가면")로 둔다. 갈래 A는 그대로 낸다.

## 2. 고르기 — 위에서부터 첫 번째
1. **머지 뒤 다시 보기**: `notes/reviewed.json` 화면마다 `issues` 번호를 `gh issue view -R vulpeszerda/moonlet <번호> --json state,closedAt`로 보고, 닫혔는데 `rechecked`에 없는 것이 있는 화면. 점검 때 "실제 모양 확인"을 빠뜨리지 않고, 끝나면 그 번호를 `rechecked`에 더한다.
2. **밀린 다시 판정**: `rejudge`의 `since`가 하루 넘게 지난 화면.
3. **이용 신호**: `usage/latest.md`의 '눈여겨볼 것'(열자마자 떠남·오류·느림) 화면 중 신호 뒤 아직 안 본 것, 위쪽 줄부터. 신호가 없으면 '화면 Top 10' 위 3개 중 `reviewed.json`에 일마다 누르는 수(질문 7) 기록이 없는 것. 표가 비었으면 하단 탭 화면부터. 파일이 없으면 건너뛴다.
4. **놓침 훑기**: `missed` 항목의 `check`대로 등록된 화면 코드를 훑어(`exclude` 빼고) 같은 종류 문제가 있는 화면 하나. 여럿이면 Top 10 위쪽(없으면 하단 탭)부터. 다 훑으면 결과를 항목에 적고 `missed`에서 지운다.
5. `rejudge`가 남은 화면.
6. 등록된 화면(`git -C C show origin/main:server/moonlet_server/ui/screens/__init__.py`) 중 `reviewed.json`에 없는 것.
7. 지난 점검 뒤 파일이 바뀐 것(`git -C C log origin/main --since=<지난 점검 날짜> -- <파일>`).
8. 보류 건의 다시 볼 조건이 찬 화면.
"아무것도 안 바뀐" sweep은 게이트(`tools/sweep-gate.py`, agent.toml `[gates]`)가 claude 없이 이미 끝냈다. 여기 왔으면 티켓 `gate.output`에 바뀐 것이 적혀 있으니 거기부터 본다. 그래도 고를 화면이 없으면 "바뀐 화면 없음"으로 done. 어느 쪽이든 done 전에 `gate.output` 끝의 "지금 값" JSON에 `ticket`을 더해 `notes/sweep-last.json`에 덮어쓴다.

## 3. 갈래 B 건이 나오면
sweep 티켓에는 블로커를 걸지 않는다. 자기 앞으로 점검 티켓을 만들어 거기에 decision을 건다.
`tf send /UX screen-review --title "<화면> 개선안 판정 기다림(sweep 점검분)" --body "<요약>" --data '{"route":"<route>"}'`
그 티켓에 `tf note`로 "sweep 점검 완료 — 초안은 designs/, 대기는 notes/pending.json"을 남겨 다시 점검하지 않게 한다. 그 뒤는 `design-decision` 스킬.

## 4. 놓침 기록 (사람이 먼저 찾은 화면 문제)
기능을 못 찾은 것("이미 있었다")뿐 아니라 배치·구조·이동 경로 문제도 든다.
- `notes/reviewed.json`의 `missed`에 {화면, 놓친 종류, `check`(다른 화면에서 같은 종류를 찾는 법), `exclude`(이미 issue로 고치는 화면)}를 더한다. 다음 sweep 2-4에서 본다.
- 먼저 그 화면의 `rejected`·`held`·`recheck`에서 넘긴 것을 다시 판정한다(LEADER-920: 원인이 이미 보고 거절한 UX-67 건이었다). 넘긴 것이 원인이면 MODULE "세 갈래 판정" 첫 단락(다듬기 기준)을, 못 본 것이면 RULES.md 일곱 질문 중 못 막은 것을 고쳐 쓴다. 새 줄을 더하지 않는다. 경위는 `notes/history.md`에 한 줄.
