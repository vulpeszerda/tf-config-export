# ST-120 — Codex 모델 목록·Compose 데스크톱 끌기·그리핀 worktree strict(DV-608)

- from: /DV, source DV-608
- Codex CLI 모델 목록: `~/.codex/models_cache.json`(`models[].slug`·`display_name`·`visibility`(list|hide)·`supported_reasoning_levels[].effort`·`default_reasoning_level`). 2026-11-09 기준 8개, 모델마다 노력 단계 다름(ultra 있는 것·없는 것). 그리핀 엔진이 이 파일로 Codex 모델 칩을 만든다.
- Compose 데스크톱 `ImageComposeScene` 시험: 터치 누름은 입력 칸 포커스를 놓고, 마우스 끌기는 `horizontalScroll`을 움직이지 않는다 — 가로 스크롤 시험은 `PointerEventType.Scroll`(scrollDelta x)로.
- 그리핀 세션은 첫 쓰기 때 worktree/main을 묻지 않는다(LEADER-604, Moonlet PR #397): `git config ikran.policy`가 strict인 레포만 자동 worktree, strict는 앱 브랜치 칩에서 켜고 끄며 git config 하나에만 저장.
