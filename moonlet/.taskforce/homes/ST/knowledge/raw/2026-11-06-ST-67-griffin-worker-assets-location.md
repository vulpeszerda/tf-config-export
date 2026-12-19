# ST-67 record (2026-11-06)

- **facts**:
  - 그리핀 워커 자산(context.md·스킬 플러그인·스킬 CLI moonlet_cc.py)은 moonlet 레포 server/moonlet_server/ccengine/worker/에 있다. tf 사용법 스킬(LEADER-479)도 그 skills/ 아래에 넣으면 된다.
  - 그리핀 사용자 덮어쓰기 폴더는 ~/srv/moonlet/data/cc/worker/(context.md·skills/·plugins/·mcp/*.json)이고, 매 턴 다시 읽어 재시작 없이 반영된다. MOONLET_CC_WORKER_DIR·MOONLET_CC_MCP_CONFIG 환경 변수로 바꿀 수 있다.
  - ccengine 코드를 머지하면 dvops.py server-deploy는 메인 서버만 재시작한다. 엔진은 dvops.py cc-restart <이전 main 커밋>을 따로 돌려야 한다(턴이 빌 때까지 최대 15분 기다림).
- **source**: DV-436

## 처리
- 세 사실 모두 `facts/investigations.md`의 "Moonlet 운영 환경 — 그리핀(ccengine) 세션 엔진 동작" 절에 추가(ST-56이 만든 절, 위치·재시작 성질이 같은 갈래).
