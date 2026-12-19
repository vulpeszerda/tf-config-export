---
name: server-deploy
description: "server/를 건드린 Moonlet PR을 머지한 뒤 운영 서버에 반영할 때"
---

# 스킬 server-deploy — 머지된 서버 PR을 운영에 반영할 때
쓰는 때: `server/`를 건드린 PR을 머지한 뒤. `tf charter DV`에 "승인 없이 하고" 줄이 있을 때만. 명령 순서·상시 승인 범위는 층 규칙 2절.

`python3 bin/dvops.py server-deploy <내 ID> <PR>`(Bash timeout 600000) — 서버 잠금 → 배포 클론 `pull --ff-only` → 서버 재시작 → /health(재시도) → 머지 커밋 포함 확인
→ pull 전..HEAD에 엔진 경로가 바뀌었으면 그리핀 세션 엔진도 도는 턴이 빌 때 재시작(UP-188, DV-878) → 잠금 풀기.
- 0: 출력(머지·HEAD·/health, 엔진 재시작이면 /v1/health)을 결과에 적는다. "…의 반영에 포함"도 0이다.
- 4: 서버는 반영, 엔진은 턴이 돌아 재시작 남음. 끊지 않는다 — 출력의 `cc-restart <커밋>`을 0이 날 때까지 다시(한 번에 7분).
- 3: "서버 반영 남음(다른 실행 <주인>이 반영 중)" — 실패 P0가 아니다(Leader가 merge_pr로 다시 보낸다).
- 1: 더 손대지 않고 /Leader에 P0 report(제목 `[운영 반영 실패] …`, 출력 원문).
- 의심되면 `svc-age`(읽기 전용)로 배포 클론의 세 서비스(server·ccengine·lanproxy)가 마지막 pull 뒤에 떴는지 본다.
- `cc-restart <커밋>`은 그 커밋..지금 HEAD로 본다 — 조사 중 시험으로 돌리지 않는다(그 사이 다른 반영이 있으면 진짜로 재시작한다, DV-878).

빠지는 것(재시작하지 않고 "사람 승인 필요"): 재시작이 운영 DB 데이터·권한을 바꿈(seed 등 — 새 빈 표만 만드는 것은 상시 승인, UP-76) · `uv run pytest` 통과를 확인 못 함 · 머지 안 된 코드.
이 재시작은 사람이 답한 승인 티켓이 있을 때만 한다.
