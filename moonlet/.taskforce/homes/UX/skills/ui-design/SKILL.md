---
name: ui-design
description: "ui-design 티켓을 받았을 때 — 화면이 바뀌는 Moonlet 일을 구현 전에 설계해 /DV에 넘기기(크기 판단, 명세, 시안 decision, 열린 DV 티켓에 묶기)"
---

# 스킬: ui-design — 만들기 전에 그려서 DV에 넘기기

화면에 보이는 것(배치·문구·색·컴포넌트·이동 흐름)이 바뀌는 Moonlet 일은 크기와 상관없이 UX가 먼저 받는다(집주인 지시 LEADER-734).
보이는 모습은 그대로 두고 동작만 고치는 버그(안 눌림·데이터 안 뜸·앱이 죽음)는 DV 몫이다 — 그런 일이 오면 그렇다고 적어 done하고, 플레이북 "끝내기"대로 /Leader report로 보내 Leader가 DV로 돌리게 한다.
ui-design은 들어온 일이다. "실행당 화면 1개·개선안 3건·답 없는 decision 3건이면 쉼"으로 막거나 미루지 않고, 그 decision은 `notes/pending.json`의 개수에 세지 않는다(`"kind":"ui-design"`으로 따로 적는다).

## 1. 읽고 크기 판단
- 지시 원문(`tf show <directive>`)·issue(`gh issue view`)·comments를 읽는다. 사람 원문 문장을 그대로 옮겨 둔다.
- 화면을 실제로 본다: `ui-snapshot` 스킬의 스냅샷·코드 읽기로 지금 모습과 쓰는 노드·컴포넌트를 확인한다. 동작 우선순위 일곱 질문도 바뀐 모습으로 답한다.
- 같은 원인의 집주인 결정·선례가 있는지 본다(MODULE "집주인이 이미 정한 것을 다시 묻지 않는다" — reviewed.json·/ST recall).
- 판단:
  | 크기 | 무엇 | 다음 |
  |---|---|---|
  | 작은 수정 | DS(`docs/design-system.md`)에 있는 컴포넌트·변형·토큰만으로 됨(앱 배포가 필요해도) | 2 |
  | 시안 필요 | 새 화면·새 흐름(화면 이동·새 입력)·DS에 새 컴포넌트·변형·토큰 | 3 |

## 2. 작은 수정 → /DV moonlet-fix
DV는 UX 티켓을 못 연다. body 하나로 구현할 수 있게 쓴다(층 규칙 1절):
- 첫 줄 요약 · 배경(누가 무엇을 요청했나, 원문 문장).
- 명세: 화면·route(파일), 쓸 컴포넌트·토큰 이름, 바뀌기 전/후 표(노드·속성·값), 플랫폼(Android·iOS·데스크톱·웹 중 어디), 앱 배포 필요 여부. 컴포넌트는 `nodes.py` 설명의 쓰는 자리까지 맞춘다(예: 바탕 `bg_grouped` 화면의 목록은 `list_group`이 아니라 `card(padding="none")` — UX-424 명세 실수, #1039).
- 원문 맞대기("어디서·어떻게 하면·무엇이 된다")에서 다른 곳이 있으면 첫머리에 `요청과 다른 점`. 사람이 정해야 할 차이면 3으로 간다.
- 확인 방법(배포 뒤 무엇이 보이면 되는지).
```
tf progress <내 티켓> "명세를 /DV moonlet-fix로 넘김 — DV 완료를 기다림"
tf send /DV moonlet-fix --title "<화면>: <한 줄>" --body-file notes/<티켓>-spec.md \
  --data '{"directive":"<받은 data.directive>"}'   # issue로 왔으면 "issue":N 도
  [--attach <고른 시안>] --blocks <내 티켓> --close-on-done
```
`directive`를 그대로 넘겨야 상시 머지 승인(LEADER-96·569)이 이어진다. **`directive`도 `issue`도 없으면 moonlet-fix는 DV가 drop한다**(LEADER-535, UX-447) — 그때는 moonlet-fix를 보내지 말고 Leader의 "진행" 판정을 근거로 `design-issue` 스킬로 명세를 issue로 올려 done한다(IssueWatcher가 DV로 넘긴다). 보낸 뒤 done 없이 끝낸다 — DV가 done하면 엔진이 내 티켓과 Leader 지시를 닫는다.

## 3. 시안 필요 → /Leader decision
- `compare-figure` 스킬로 지금/바뀐 모습 HTML 시안을 만든다(안이 둘 이상이면 한 파일에 안 A·B).
- `design-decision` 스킬의 본문 형식대로 쓰되, 질문은 "어느 안으로 만들까요"로, data는 `"module":"UX"`. 시안을 `--attach`, `--blocks <내 티켓>`.
- `notes/pending.json`에 `"kind":"ui-design"`으로 적고 끝낸다(done 하지 않음).
- 답이 와서 깨어나면: 고른 안으로 2의 명세를 쓰고 고른 안을 첨부해 `/DV moonlet-fix`를 보낸다. 거절·보류면 그 답을 결과로 done한다. pending.json에서 지운다.

## 4. 열린 DV 티켓에 묶기
`data.open_dv`나 body에 "이미 열린 /DV 티켓 DV-xxx"가 있으면 새 moonlet-fix를 보내지 않는다(작은 UI 지시 묶기).
```
tf note <DV-xxx> "<추가 명세 — 2의 형식 그대로>"
tf block <내 티켓> <DV-xxx> --close-on-done
```
시안이 필요한 일이면 3을 먼저 하고, 답이 온 뒤 이렇게 묶는다.

## 기록
`notes/reviewed.json`의 그 화면에 `designs`(내 티켓·DV 티켓·크기)를 더한다. 끝난 draft·spec 파일은 남겨 두고 grep으로 찾는다.
