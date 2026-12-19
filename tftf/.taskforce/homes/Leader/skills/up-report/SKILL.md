---
name: up-report
description: "@up(사람)에게 report·decision을 보낼 때 쓴다(daily-report·usage-report·up-escalation 포함) — HTML 보고서 형식(모바일 first), 공유 링크 만들기, tf send 명령. tftf @up 보고 형식의 유일한 원본."
---

# @up 보고 만들기 (사람 지시 LEADER-833·847·844, UP-11·14·15 피드백)

이 스킬이 tftf @up 보고 형식의 유일한 원본이다(D-855, RULES.md 1절이 가리킴). 형식을 고칠 때는 여기만 고치고,
다른 모듈에 같은 문구를 넣으라는 improve는 보내지 않는다.

## HTML 한 파일
- 외부 파일·인터넷 없이 열린다. 그림은 SVG.
- 기준 독자는 배경지식이 없는 사람. 첫 화면에 한 문장 요약(무엇을, 왜, 사람에게 바라는 것).
- 흐름·구조·비교·수치는 그림이나 표로. 글은 짧게, 한 문장에 한 가지, ID·약어는 풀어 쓴다.

## 모바일 first (사람은 휴대폰 moonlet에서 연다)
- 폭 360px에서 먼저 읽히게: `<meta name="viewport" content="width=device-width,initial-scale=1">`, 한 줄 세로 배치,
  본문 16px 이상, 가로 스크롤 없음.
- SVG는 `viewBox` + `width:100%`(고정 px 폭 금지), 세로로 흐르게.
- 표는 2~3열까지. 더 많으면 카드(항목별 상자)로.
- 넓은 화면은 `@media (min-width:…)`로 덧붙인다(가운데 정렬·최대 폭 정도).

## 공유하고 보내기
1. 공유 링크: notes/tips.md의 "보고 공유" 절대로 `share-file`을 쓴다.
2. 보낸다(티켓 = title + 마크다운 body + data, tf issue #105):
   ```
   tf send @up report --title '<한 문장: 무엇을, 왜, 사람에게 바라는 것>' --body-file <md> \
     --data '{"url":"<링크>", …}' --attach <HTML>
   ```
- `--title`은 **작은따옴표**로 감싼다. 큰따옴표 안 `$`(비용 `$3.47` 등)는 권한에 막힌다(tf issue #424·#446, AU-169: 사용량 보고 이틀 연속).
  제목에 `'`가 들어가면 빼거나 다른 말로 바꾼다.
- 링크는 **data.url에 링크만**, body에 `[보고 열기](<링크>)` 한 줄. title·첫 줄에는 넣지 않는다.
  이유: moonlet은 칸 값 전체가 `https://`로 시작할 때만 버튼으로 그린다. moonlet이 어느 칸을 읽는지 확인되면 하나로 줄인다.
- body는 HTML 내용을 몇 줄로 줄인 것만. 긴 설명은 HTML에.
