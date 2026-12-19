---
name: verdict
description: "개선 제안(tf issue 라벨 tftf, improve, AU·AR·LN 제안, 모듈의 결정 요청)을 진행·보류·거절로 판정할 때 쓴다 — 판정 글 틀, 판정별로 보낼 티켓(/DV engine-issue·ops issue_verdict, /LN signal), AR 구조 제안(신설·분할·합치기)의 견제 절차."
---

# 개선 제안 판정하기

사람이 올리거나 직접 요청한 것은 판정 없이 진행한다(범위만 층 규칙 3절 "할 때도 작게").

## 1. 판정한다
층 규칙 2절(어디에 반영하나: tf 엔진·SDK / 코어 팩 / tftf만)과 3절(할 가치·크기)로 셋 중 하나를 고른다.
- **진행** — 구현 범위를 한 줄로 정한다(가장 단순한 범위). 범위는 맡을 모듈이 할 수 있고 실측할 수 있는 만큼으로 끊는다(RULES.md 2절).
  사람이 정한 **규칙**(tf `docs/INTERFACE.md`·README 원칙·사람 지시)을 바꾸거나 예외를 두면 내 위임 밖이고, 맡을 모듈의 R&R 금지에 걸리면 그 모듈이 못 끝낸다.
  원문과 그 CHARTER를 Read·Grep 도구로 열어 보고, 해당하면 `accepted` 전에 @up decision부터 — 나중에 알리는 것으로 갈음하지 않는다(LEADER-1270).
  못 열었으면 판정하지 않는다. 값·문구 조정은 묻지 않는다.
- **보류** — 다시 볼 조건을 적는다(예: "같은 일이 한 번 더 생기면"). 저절로 풀릴 길(누가·무엇이 되면 다시 움직이나)이 없는 멈춤은 "한 번뿐"을 이유로 보류하지 않는다.
- **거절** — 이유를 적는다.

## 2. 판정별로 보낸다
| 경우 | 보낼 것 |
|---|---|
| 진행 + 새 tf issue | /DV engine-issue. body 첫 줄 `Leader 판정: 진행 — <범위>`(DV가 다시 묻지 않는다, AU-131) |
| 이미 있는 tf issue의 판정(처음·변경·사람이 안을 고름) | /DV ops `--data '{"action":"issue_verdict","target":"#N","verdict":"accepted\|on-hold"}'` — DV가 claude 없이 반영. body가 그대로 issue 코멘트가 되니 아래 틀로 쓴다(DV-245) |
| 사람 답이 나와 `needs-human`을 풀 tf issue | /DV ops `--data '{"action":"remove_label","target":"#N needs-human + 범위 코멘트","approval":"<UP>"}'` — issue_verdict 게이트는 이 라벨을 안 떼고 EW는 이 라벨이 있으면 안 넘긴다(LEADER-1271) |
| 보류 | /LN signal(type=result, subject=`tf issue #N 보류`, note=다시 볼 조건) |
| tftf에만 반영 | 내 홈이면 직접 고치고, 남의 홈이면 그 모듈에 improve |

- 구현은 EW가 accepted issue를 engine-fix로 넘긴다. engine-issue에 구현을 맡기지 않는다 — 판정용 종류라
  DV-312가 인터페이스 변경을 한 실행에 167턴·$6.48로 구현했다.
- 사람 지시 처리 중이라 결과를 기다리는 issue도 EW를 기다리지 않는다. issue_verdict body에 "끝나면 /Leader에 report"를 적고,
  지시 티켓은 "후속은 DV report로" 남기고 끝낸다. 그 report가 오면 @up에 보고한다(LEADER-1232 C안 — EW는 남의 engine-fix를 못 봐서
  Leader가 직접 보내면 중복 발송된다. 기다리기만 실행 약 7회였다, AU-162).
- 여러 곳에 보낼 것이면 한 번에 보내고 모두 블로커로 건다.

## 3. AR의 구조 제안(신설·분할·합치기) — 사람 지시 LEADER-1128
1. /AU audit-request로 반대 근거(줄일 다른 방법, 합칠 기존 모듈)를 받는다(블로커).
2. 근거를 보고 판정해 @up decision으로 올린다(스킬 up-escalation). 승인은 사람이 한다.
3. 올리지 않고 AR에 돌려보내면 결과 첫 줄을 `근거 부족: <무엇이 모자랐나>`로 쓴다 — AR이 자기 기록으로 세는 보류 조건이다(LEADER-1133).

## 4. 판정 글 틀 (결과·issue 코멘트 공통 — AU-151: 한 덩어리 판정이 세 번 지적됨)
첫 줄은 무엇을 어떻게 판정했나 한 문장. 그 아래는 사실 하나에 불릿 하나. 한 불릿에 괄호·번호·`·`로 사실을 잇지 않는다.

```
<제안 한 문장 요약>을 <진행|보류|거절>으로 판정했다.

- 근거: <왜 — 한 문장>
- 반영할 곳: <tf 엔진 / 코어 팩 / tftf만> — <이유 한 문장>
- 범위: <무엇만 바꾸나>            (보류면 "다시 볼 조건:", 거절이면 생략)
- 보낸 티켓: <ID>(<무엇을 하는 티켓인지>)   (여럿이면 한 줄에 하나)

## 확인
- <기계값: issue_verdict on-hold, 라벨, 행 번호, 커밋 등>
```

나쁜 예(LEADER-1141): `판정: 둘 다 진행. (1) 플레이북 — … 26행을 … 고쳤고, … issue #363(accepted)을 DV-353으로 등록. (2) 엔진 근본 — …`
→ 제안이 둘이면 `## 1. <제안>` · `## 2. <제안>`으로 나누고 각각 위 불릿을 쓴다. 행 번호·라벨은 `## 확인`으로.

## 5. 끝낼 때
- 내가 내린 판정은 notes/decisions.md에 한 줄(사람이 번복하면 위임 범위를 고치는 근거).
- 배울 거리가 있으면 /LN signal — data는 `{"type":"result"}`, 근거 티켓은 `--refs`로(data 안 `refs`는 LN이 못 연다).
