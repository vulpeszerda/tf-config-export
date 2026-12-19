---
name: daily-report
description: "매일 09:00 daily-report 티켓을 처리할 때 쓴다 — 모을 항목, 각 항목을 뽑는 tf observe 명령, title·body 모양."
---

# daily-report (매일 층 전체 보고 → @up)

시작점은 `grep "다음 daily-report" notes/pending.md`의 시각이다. 아래 `<since>`가 그 값이다. 장부는 통째로 열지 않는다.

## 모을 것 — 먼저 명령 하나
`python3 tools/daily-collect.py <since> work/<티켓>` 한 번으로 아래 표의 명령 값이 거의 다 나온다(LEADER-1303 — 하나씩 뽑던 때 76턴 $0.97):
종류별 처리·열린 것 · R&R·규칙·목표 변경과 tf 버전 이벤트 · DV가 done 한 티켓(결과 첫 줄) · 순 복잡도 줄 앞부분(기준선 대비 %, 코드 줄 수는 `--stats`의 `sizes.code_lines`) ·
decisions.md 제목 · pending "넣을 것". 원본은 그 폴더에 남는다. 아래 표는 각 값이 어디서 오나와, 스크립트가 못 내는 것(열린 티켓 내용·AU 감사 줄이기:더하기)을 볼 때만 쓴다.

| 항목 | 어디서 |
|---|---|
| 오늘 처리량·막힌 일·결정 대기 | `tf observe --stats --since <since> > work/<티켓>/stats.json` 뒤 jq로 필요한 칸만(통째 1.8만 자, LEADER-1192), 열린 티켓 |
| 직접 내린 결정(direct_decisions) | `grep -n "^## " notes/decisions.md` — 이 파일엔 아직 안 실린 것만 있다 |
| R&R 변경 — 모듈·승인 티켓·요약 | `tf observe --type module.charter_updated --since <since>` |
| 규칙·목표 변경 — 한 줄씩 | `module.rules_changed`·`module.goals_changed` |
| tf 버전 — "tf 버전 a → b" 또는 "tf a → b 실패: 이유(되돌림 여부)", 앞 7자 | `tf observe --type engine.upgrade --since <since>`의 `engine.upgraded`·`engine.upgrade_failed`(tf issue #122) |
| DV가 머지한 tf 수정(report 없이 끝난 것 포함) — 한 줄씩 | `tf observe --type ticket.transition --since <since>`에서 `/DV`가 done 한 티켓 → `tf show`로 결과 title·PR 번호(AU-16 지적 1) |
| 순 복잡도 추세(사람 지시 LEADER-1122) — 층 규칙 글자 수 · 모듈별 prompt_chars(기준선 대비 %) · tf 코드 줄 수 · 단순화 감사 줄이기:더하기 | prompt_chars = `tf observe --type run.ended --since <since> --limit 3000 > work/<티켓>/runs.json` 뒤 jq로 모듈별 마지막 `.summary.prompt_chars`만(통째 0.95만 자, LEADER-1258), 기준선 = AU `notes/prompt-baseline.json`(Read) · 층 규칙 = `tf rules`의 [1] 절 길이 · 코드 줄 수·비율 = 그날 DV 머지·AU 감사 결과. 값은 `notes/complexity-trend.md`에 하루 한 줄 더하고, 보고엔 전날·첫 값과 비교만 |
| 따로 적어 둔 것 | `grep -n -A8 "^## daily-report에 넣을 것" notes/pending.md` |

`tf observe` 원본은 길다 — 통째로 Read 하지 말고 jq로 필요한 칸만 본다(issue #313·#460).

## 쓰는 모양
- title 예: "오늘 12건 처리, 사람 결정 1건 대기 — tf issue 판정 기준 변경"
- body: `## 처리한 일` · `## 막힌 일` · `## 결정 대기` · `## 내가 내린 결정` · `## R&R·규칙 변경` · 맨 끝 `## 확인`
- HTML·공유 링크는 스킬 up-report대로.
- 보낸 뒤 장부를 치운다: pending.md의 "다음 daily-report" 줄을 이번 보고 시각으로 바꾸고 "daily-report에 넣을 것" 절을 비운다.
  decisions.md에서 이번에 실은 항목은 `notes/archive/decisions-<YYYY-MM>.md` 끝으로 옮긴다.
