# ST-56 record (2026-11-05)

- **facts**:
  - 그리핀(Moonlet Claude Code 세션) 엔진의 첫 쓰기 worktree/main 게이트는 등록한 레포 안 경로만 묻는다. 레포 밖 경로 쓰기는 게이트 없이 지나가고, 그 경로가 .claude/ 같은 보호 경로일 때만 Claude Code가 승인 MCP로 [허용]/[거부]/[항상] 카드를 띄운다(카드에 전체 경로가 보임).
  - 진짜 claude(haiku)는 상대 경로 .claude/x를 세션 레포가 아니라 위쪽 폴더(~/workspace/moonlet/.claude)로 풀어 쓴 적이 있다. 시험 프롬프트에는 절대 경로를 준다(dvops.py cc-live-p2).
  - 엔진 코드(server/moonlet_server/ccengine/ 등) PR 머지 뒤 엔진 재시작은 DV의 python3 bin/dvops.py cc-restart <이전 배포 클론 커밋>으로 한다(설계 AR-30 6.2, 상시 승인 UP-188).
- **source**: DV-377

## 처리
- 앞 두 사실(게이트가 레포 밖 경로는 안 묻고, 상대경로가 위쪽 폴더로 풀리는 버그)은 새 절
  `facts/investigations.md`의 "그리핀(ccengine) 세션 엔진 동작"으로 추가.
- 세 번째 사실(cc-restart 도구)은 기존 "Moonlet 운영 환경 — 배포 판단 도구(dvops.py)" 절에
  한 줄 보강. owner-decisions.md의 "Claude Code 세션(그리핀)" 절(UP-188)에는 이미 재시작이
  상시 승인이라는 결정이 있으므로, 거기에는 "구체적으로 이 명령으로 한다"는 참조만 덧붙임.
