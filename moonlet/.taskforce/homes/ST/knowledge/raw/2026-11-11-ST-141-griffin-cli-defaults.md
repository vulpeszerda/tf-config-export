# ST-141 (출처 DV-763) — 그리핀 4개 에이전트 CLI의 "기본"(모델·노력 안 줌) 실제 값 보는 법과 2026-11-11 실측치

- 그리핀 에이전트 CLI의 기본(모델·노력 안 줌) 실제 값은 이렇게 알 수 있다(2026-11-11 실측):
  - **Claude Code** — 모델은 stream-json init 줄 `model`, 노력은 Stop 훅 입력 `effort.level`(훅 env `CLAUDE_EFFORT`, 대화 기록 jsonl에는 노력이 없음).
  - **Codex** — `~/.codex/sessions/<날짜>/rollout-*-<thread>.jsonl`의 `turn_context`(`model`, `collaboration_mode.settings.reasoning_effort`; 노력 안 주면 null이라 `~/.codex/models_cache.json`의 그 모델 `default_reasoning_level`을 봐야 함).
  - **Kimi Code** — `~/.kimi-code/config.toml`의 `default_model`·`[models.x].default_effort`, 턴 뒤 `sessions/*/<id>/agents/main/wire.jsonl`의 `llm.request`(`modelAlias`·`thinkingEffort`).
  - **grok** — init 줄 `model`, `~/.grok/sessions/<cwd URL인코딩>/<id>/summary.json`(`current_model_id`·`reasoning_effort`).
- 2026-11-11 기본 값: Claude `claude-opus-5-5[1m]`·medium(앞 보고의 high는 틀림), Codex `gpt-6.1-sol`·low, Kimi `kimi-code/kimi-for-coding`(K2.8 Preview)·max, grok `grok-4.7`·high.
- 운영 엔진 실제 세션으로 확인하는 명령: DV 홈 `python3 bin/dvops.py cc-live-defaults <ID> claude codex kimi grok`.

관련: moonlet.LEADER-708(요청), moonlet.DV-763(처리 중).
