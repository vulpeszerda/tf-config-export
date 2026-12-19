# ST-138 (출처 DV-756) — claude CLI의 per_turn_effort_active와 실제 effort 단계 위치

- 그리핀 effort(생각 깊이) 기본값 표시 작업(DV-756)에서 claude CLI 2.1.281의 init 줄을 조사하며 확인한 사실이다.
- `per_turn_effort_active`는 effort 단계 값이 아니라 **보내는 방식**을 나타낸다. true면 effort를 턴 안에 실어 보내 effort를 바꿔도 프롬프트 캐시가 유지되고, false면 맨 위 파라미터로 보내 effort를 바꾸면 캐시 앞부분을 다시 써야 한다. 근거: 설치본 안 SDK 스키마 설명.
- 실제 effort 단계(low…max, 모델에 맞춰 낮춘 뒤 값)는 init 줄에 없고, 훅 입력 공통 필드 `effort.level`과 `CLAUDE_EFFORT` 환경 변수에서 읽어야 한다.
- Moonlet 그리핀은 PR #491부터 PreToolUse 훅에서 이 값을 읽어 기본 effort 칩에 보여 준다.
