---
name: proposal-and-effects
description: "improve·decision을 보낼 때(양식·임시 대책 주의·효과 장부 한 줄)와, learn에서 다시 볼 날이 지난 효과 장부 항목을 잴 때 쓴다."
---

# 제안 보내기와 효과 재기

## 보낼 때 양식
- decision: title = 바꾸자는 것 한 문장, body = 배경(어떤 신호가 몇 번) → 제안(반영할 곳과 이유) → 근거 요점,
  data = question · recommendation · reasons(근거 티켓 ID). 확인용 값은 data나 body 맨 끝 `## 확인`에.
- 보류 다시 판정: title "보류 <대상> 다시 판정", body = 보류된 제안 요약 → 다시 볼 조건 → 채운 신호. 보류함 항목에 요청 티켓을 적는다.
- improve·decision 모두 body에 `## 효과 기준`, data에 `effect`(metric · current · target · review_on · stage = 플레이북/규칙/엔진).

## 임시 대책(근본 수정 전까지 쓸 땜질)
- 근본 수정과 같은 일을 하는 두 번째 방법이 되기 쉽다. 근본 수정이 막혔거나 오래 걸릴 때만 낸다.
- 받은 티켓의 related(같은 trace·같은 tf issue로 이어진 열린 티켓, #306)에 진행 중인 수정이 있으면 내지 않는다.
- related는 받은 순간의 열린 티켓만 보여 준다. 그래서 body 첫머리에 적는다:
  "먼저 볼 것: 그 issue의 /DV engine-fix가 열려 있거나 issue가 닫혔으면 할 일 없음으로 끝낸다"(LN-252, #302 때 헛돈 결정).

## 효과 장부(notes/effects.md)
보낸 뒤 한 줄 넣는다(파일이 없으면 만든다):
`- <보낸 티켓> · <대상> · <지표>: <현재>→<목표> · 단계: <stage> · 다시 볼 날: YYYY-MM-DD · 상태: 재는 중`
- 상태는 재는 중/효과 있음/다시 엶.
- 사전 확인(팩 `tools/learn-gate.py`)이 `다시 볼 날: …상태: 재는 중` 문구로 기한을 찾는다. 이 형식을 바꾸지 않는다.

## learn에서 재기
다시 볼 날이 지난 '재는 중' 항목을 signals.md로 잰다.
- 목표에 닿음 → 상태를 효과 있음으로 바꾸고 signals.md에 한 줄.
- 줄었지만 못 미침 → 다시 볼 날을 한 번만 미룬다.
- 안 줄었거나 재발 → 한 단계 위로 다시 연다(플레이북이었으면 그 모듈에 규칙으로 improve, 규칙이었으면 /Leader에 엔진·구조 decision).
- 재발 signal이 오면 날짜를 기다리지 않고 바로 다시 연다.
