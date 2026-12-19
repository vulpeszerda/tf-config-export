---
name: daily-report
description: "매일 층 전체 보고(@up report)를 쓸 때"
---

# 스킬: daily-report — 매일 층 전체 보고(@up report)를 쓸 때

같은 날 sweep이 doing이면 그 뒤에 선다(`tf block`). `notes/holds.md`의 "매 daily-report" 줄도 이 실행에서 잰다.

## 실을 것
- 처리량 · 막힌 일(누가·무엇이 되면 풀리나) · 결정 대기 · 직접 결정(`notes/decisions.md` 어제 뒤 줄 → `data.direct_decisions`)
- R&R 변경: `tf observe --type module.charter_updated --since <어제 보고>` — 무엇이·왜·어느 승인 티켓으로. 하나도 빠뜨리지 않는다.
- 규칙·목표 변경: `module.rules_changed`·`module.goals_changed`
- `notes/pending-report.md`에 모인 줄(실은 뒤 비운다).
- 그날 끝낸 지시(directive): 더는 따로 보고하지 않으므로(UP-185) 여기서 모아 싣는다. `tf observe --type ticket.transition --since <어제 보고>`에서 `to=="done"`인 LEADER 티켓을 모은다 — `by`가 `@engine`인 것(`--close-on-done`으로 닫힌 것, 결과 첫 줄이 "DV-N 결과:"라 둘째 줄이 요약)도 넣는다. 종류는 `tf observe --type ticket.created`의 `kind`로 골라 `directive`만, 결과 한 줄씩. 결과에 "결정 요청·머지 승인 대기·멈춤"이 남았는데 이어진 티켓이 없거나, 끝난 설계(/AR)를 받을 구현 티켓이 없으면 끊긴 일이다 — 이 실행에서 잇는다(LEADER-568: LEADER-556 3번 결정, AR-40).
- 서버 반영·앱 배포(상시 승인): 버전·커밋·`/health`·`latest.json` 결과만.
- tf 버전: `tf observe --type engine.upgrade --since <어제 보고>`의 `engine.upgraded`·`engine.upgrade_failed`로 "tf a → b" 또는 "tf a → b 실패: 이유(되돌림 여부)" 한 줄(앞 7자). 할 일 없는 업그레이드는 incident가 오지 않으므로 여기서만 보인다(taskforce-engine #231).
- **순 복잡도 추세**: 층 규칙 글자 수 · 모듈별 `prompt`(홈 글 합) · tf 코드 줄 수를 `tf observe --stats`의 `sizes`로 받아, 매일 `{at, sizes}` 한 줄을 `notes/complexity.jsonl`에 더한다. 오늘 값과 첫 기록·7일 전 대비 증감을 `## 순 복잡도`에 싣는다(taskforce-engine #342).
- Sentry: /SentryWatcher의 08:40 요약 report(fyi)를 `## Sentry`로 싣는다 — 새·회귀·급증 수, 만든 GitHub issue, 대기, 무료 한도 사용률. 그 report를 받은 실행이 `notes/pending-report.md`로 옮겨 두고, 안 옮겨졌으면 `tf observe --type ticket.created --since <어제 보고>`에서 `/SentryWatcher` report를 찾는다(LEADER-905).
- moonlet-fix·/UX 점검 결과: report로 오지 않는다. `tf observe`로 그날 done된 /DV moonlet-fix와 /UX screen-review·sweep 결과(올린 issue·결정 요청·보류·거절)를 모아 싣는다(LEADER-90, LEADER-375).

`tf observe` 출력은 길다 — 화면으로 받거나 통째로 Read 하지 말고 `work/<티켓>-stats.json`·`work/<티켓>-transitions.json`처럼 파일로 받아 필요한 칸만 본다(통째로 받으면 그 뒤 모든 턴이 다시 읽는다, taskforce-engine #313·#460). jq가 열려 있으면 `jq -c '.total|del(.usage)'` · `jq -c '.groups[]|{to,kind,received,open,outcomes}'` · `jq -c '.[]|select(.by=="/DV" and .to=="done")|{at,ticket}'`, 막히면 Grep·Read offset.

## Claude 사용량
- 모듈별: `tf observe --stats --since <어제 보고>`(IssueWatcher 빼고 실행 수·run_min·토큰·비용).
- 비싼 티켓·도구: `tf observe --usage --since <어제 보고> --limit 5`(비용 큰 순서, 도구별 호출·늘린 토큰). 따로 usage-report 타이머는 두지 않는다 — 이 단락이 그 몫이다(LEADER-384).
- 지시 흐름 비용: `sh scripts/directive-cost.sh <어제 보고>`(막히면 `tf observe --usage … --limit 10000`을 `work/`에 받아 `scripts/directive-cost.jq` 식을 jq에 그대로) 한 줄 — 지시당 Leader 깨어남·흐름당 비용·Leader 몫. **주 1회(목요일 보고)**만 지난 7일로 잰다. 기준(LEADER-433 전, 10-28~11-04): 2.9번 · $7.50 · 31% → 11-05~11-12 1주: 1.4번 · $6.67 · 11%(LEADER-761).
- 전날보다 비용이 30% 넘게 늘었거나 한 티켓이 10달러를 넘으면 그 티켓과 많이 쓴 도구를 따로 적는다. 까닭이 반복되면 그 모듈에 improve(AU-9).

## 이용 기록
이용 기록은 집주인이 "주기적 개선에 쓰라"고 한 것이다(LEADER-160). 싣기만 하고 넘기지 않으면 아무도 고치지 않는다(LEADER-401).
- `~/srv/moonlet/data/usage/latest.md`(읽기만)에서 신호를 고른다: '눈여겨볼 것' 전부 + 기능 실패율 20% 이상(3회 이상) + 느린 API p95 5초 이상.
- `notes/usage-seen.md`(신호 · 맡긴 티켓 · 날짜)에 없는 신호는 이 실행에서 /DV ops(`action=usage-investigate`)로 한 티켓에 모아 보낸다 — 원인 조사, 고칠 것은 Moonlet issue, 아니면 보류 조건. 보낸 뒤 그 줄을 덧붙인다.
- 이미 맡긴 신호가 맡긴 지 7일(요약 기간) 뒤에도 남으면 한 번 더 보낸다.
- 오류 신호는 대부분 회선 끊김·재시작·메모리 탓으로 보류된다(10-31~11-22, LEADER-1012). 고칠 거리는 주로 **쓰는 모양**에서 나온다 — /UX sweep은 안 본 화면을 고를 뿐 이용 기록으로 고르지 않는다(LEADER-417).
- **주 1회**: `usage-seen.md`의 마지막 `흐름` 줄 날짜에서 7일이 지났으면(요약 기간은 매일 하루씩 밀려 기간 비교로는 매일 걸린다, LEADER-437) 이 실행에서 셋을 한다.
  1. **쓰는 모양 신호** — 요약의 `## 쓰는 모양` 단락(안 쓰는 기능·끝까지 못 간 흐름·같은 동작 반복·오가는 경로, LEADER-1012)에서 화면 하나 고르고 1~2개를 /UX screen-review(`concern`에 그 신호 수치, "더 적은 손으로 같은 일을 하게")로 보낸다. 앞선 흐름 점검이 본 화면·보류 조건이 안 바뀐 신호는 뺀다. 단락이 없거나 비면 아래 2번만.
  2. 화면 Top 10에서 많이 쓰는데 오래 머무는 화면(방문 20회↑ 중 머문 시간 상위) 하나 — 1번과 같은 화면이면 하나로 합친다.
  3. **주간 이용 개선 보고**(아래).
  보낸 것마다 `- 흐름 <기간> · <화면> · <신호 한 줄> · <티켓>`을 덧붙인다.
- **주간 이용 개선 보고**(집주인이 "루프가 안 도는 것 같다"고 한 까닭이 결과가 안 보여서였다, LEADER-1012): daily-report와 따로 @up report(title "주간 이용 개선 보고 — 찾은 것 N · 바꾼 것 N · 보류 N")를 보낸다. 범위는 `usage-seen.md`의 지난 7일 줄(오류·흐름 모두). 각 줄의 맡긴 티켓을 `tf show`로 보고 표 하나로: `찾은 것(신호·수치) | 맡긴 곳 | 결과: 바꾼 것(issue·PR·배포 버전) / 보류(이유·다시 볼 조건) / 진행 중`. 오류 조사 여럿이 같은 이유로 보류됐으면 한 줄로 묶는다. 끝에 "다음 주에 볼 것"(이번에 보낸 흐름 점검) 한 줄. 결정할 것은 섞지 않는다.
- 2번과 함께 그리핀 화면(`admin.cc*`) 하나도 고른다(1·2번이 이미 그리핀 화면이면 겸한다) — Top 10에 없어도 그리핀 화면 중 방문·머문 시간이 가장 큰 것(집주인이 그리핀 개선을 지시로만 받아 왔다, LEADER-560). 요약의 send·answer 수는 버튼 클릭이라 턴·권한 카드(ask) 수와 다르다 — 세션당 턴 수·ask 응답 시간·답 안 된 ask가 필요하면 /DV ops(`{"action":"griffin-usage","target":"<시작일> <끝일>"}`, DV 홈 `bin/dvops.py griffin-usage`)로 받아 `concern`에 붙인다(DV-537).
- 보고에는 신호 · 맡긴 티켓 · 지난 조사 결과(고친 issue·보류)를 싣는다.

## 형식
- @up report, `data.summary` 필수. 결정이 필요한 항목은 report에 섞지 않고 항목마다 decision으로 따로 묻는다.
- body 단락: `## 처리한 일` · `## 막힌 일` · `## 결정 대기` · `## 내가 내린 결정` · `## R&R·규칙 변경` · `## 순 복잡도` · 맨 끝 `## 확인`.
