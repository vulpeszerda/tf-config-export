---
name: compare-figure
description: "진행 건의 지금/바뀐 모습 비교 그림을 만들 때"
---

# 스킬: compare-figure — 지금/바뀐 모습 비교 그림 만들기

진행 건(갈래 A·B)마다 그림을 하나씩 만들 때 읽는다.

## 파일
- `designs/UX-<n>-<route>-<번호>.html`(route의 `/`는 `-`로). 단일 HTML — 외부 파일·폰트·인터넷 없이 열린다.
- `<title>`은 `개선안 #<번호> — <한 줄 요약>`.

## 그리는 법
- 한 파일에 왼쪽 "지금", 오른쪽 "바뀐 모습". 가로 360dp 폰 틀, 780dp에 첫 화면 끝 선, 바뀐 곳에 표시, 아래에 수치 표(대비·sp·dp 전/후).
- "지금": 스냅샷 `phone.png`를 HTML 안에 base64(`<img src="data:image/png;base64,…">` 또는 SVG `<image>`)로 넣고 "지금 = 실제 스냅샷(시험 데이터, 커밋 <7자>)"이라고 적는다. 첫 화면 밖이 문제면 `full.png`도 넣는다.
  - base64가 권한에 막히면 SVG 근사로 그리고 "지금 모습은 근사, 실제는 첨부 phone.png"라고 적은 뒤 `phone.png`를 `tf attach`로 따로 붙인다.
  - 스냅샷이 없으면 코드에서 SVG로 다시 그리고 "지금 모습은 코드에서 다시 그린 근사"라고 적는다.
- "바뀐 모습": SVG로 그리고 "바뀐 모습은 근사"라고 적는다. 위 고정 영역은 top app bar 하나, 화면 제목·기능 버튼은 그 안에.
- 대비가 많으면 HTML 안에 JS로 WCAG 계산 표를 넣어 손 계산과 맞춰 본다(`python3`·`node`는 막힘).
- **집주인은 시안을 360px 휴대폰(Moonlet tf 메뉴)에서 본다(UX-288).** 360px 폭에서 가로로 잘리는 것이 없어야 한다:
  `<meta name="viewport" content="width=device-width">`, 모든 SVG는 `viewBox` + `style="width:100%;height:auto"`(고정 width 금지),
  폰 틀·카드·표는 `max-width:100%`(지금/바뀐 모습은 좁으면 위아래로 쌓이게 `flex-wrap:wrap`), `pre`·코드·긴 줄은 `overflow-x:auto` 또는 `white-space:pre-wrap;word-break:break-all`. 표는 `width:100%;table-layout:fixed` + 칸 `word-break:keep-all;overflow-wrap:anywhere`로 폭 안에 접히게 하고 3열을 넘기지 않는다(넘으면 안마다 카드로 쌓는다) — 캡처는 가로 스크롤을 못 보여 줘 스크롤 상자로 때우지 않는다(UX-374: `max-width:1150px` 표가 412px에서 잘림).
  보내기 전에 HTML을 다시 읽어 360 넘는 고정 폭이 남았는지 Grep으로 찾는다(`width="[4-9][0-9][0-9]|width:\s*([4-9][0-9][0-9]|[0-9]{4})px|min-width`, `max-width:` 뒤 px 값도).

## 붙이기
`tf attach <파일>`로 sha256 전체(64자)를 받아 둔다. issue·decision에 그대로 쓴다.
