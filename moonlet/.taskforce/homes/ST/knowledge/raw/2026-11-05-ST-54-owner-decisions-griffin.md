# ST-54 record (2026-11-05)

- **facts**:
  - Moonlet의 Claude Code 세션 기능 메뉴 이름은 "그리핀"이다(UP-189, 추천 "Claude Code"와 다름). 메뉴 키 admin.cc·코드 이름은 그대로.
  - 세션 엔진 launchd com.stellaforge.moonlet.ccengine 설치는 집주인이 승인했다(UP-187).
  - 엔진 코드(ccengine/) PR이 머지되면 DV가 승인 티켓 없이 엔진을 재시작해도 된다 — 설계 AR-30 6.2 절차(빈 때를 15분까지 기다림, 끊긴 세션은 보고)대로(UP-188 상시 승인).
- **source**: UP-187, UP-188, UP-189
- **tags**: owner-decision, claude-sessions, griffin

## 처리
- `facts/owner-decisions.md`에 새 절 "Claude Code 세션(그리핀)"으로 추가.
- `knowledge/index.md` 태그 표에 claude-sessions·griffin·owner-decision 추가.
