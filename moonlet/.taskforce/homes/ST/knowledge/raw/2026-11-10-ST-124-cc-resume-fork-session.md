# ST-124 — Claude Code headless resume-session-at·fork-session 실측 (DV-652)

- from: /DV, kind: record, source: DV-652
- trace: /:LEADER-641 (LEADER-641 그리핀 '다시 받기' 아이콘 → LEADER-642 다른 에이전트 확장 → DV-652 구현)

## facts
- Claude Code headless(claude -p, 맥미니 운영 엔진)에서 `--resume <대화ID> --resume-session-at <assistant 줄 uuid> --fork-session`이 실제로 동작한다: init 줄에 새 session ID가 오고, 앞 답까지의 문맥이 이어지며, 그 뒤 `--resume <새 ID>`가 같은 ID를 잇는다(2026-11-10 dvops cc-live-regen 실측).
- stream-json의 assistant 줄에는 uuid와 session_id가 실려 있다 — Moonlet 세션 엔진은 PR #425부터 text 이벤트 data에 uuid·session으로 저장한다.
