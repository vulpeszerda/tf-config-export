# ST-77 — Codex CLI 실측 사실(DV-471)

- from: /DV, source: DV-471
- kind: record (investigation), fyi

## facts
- Codex CLI는 npm 전역 @openai/codex로 설치(/opt/homebrew/bin/codex, node 스크립트 — launchd에서는 /opt/homebrew/bin/node로 띄움). 이 맥 ~/.codex는 ChatGPT 로그인이 이미 돼 있다(2026-11-06, codex-cli 0.166.0).
- Codex workspace-write 샌드박스는 .git을 늘 읽기 전용으로 둬 worktree에서 git add·commit이 실패한다(writable_roots에 .git을 더해도). 바깥 sandbox-exec로 감싸면 Codex 도구가 sandbox_apply: Operation not permitted로 죽는다. 그래서 그리핀 Codex backend는 danger-full-access + 엔진 뒤 그물(grok_cut)만 쓴다.
- codex exec --json은 글자 조각 없이 메시지 단위 agent_message만 낸다. 이어 하기는 exec resume <thread_id>, 기록이 없으면 stderr에 no rollout found. 할 일 목록 도구는 exec에 없다.
- Codex 실측 스크립트: python3 bin/dvops.py codex …(DV 홈), 운영 엔진 두 턴 확인: dvops.py cc-live-backend <ID> codex.
