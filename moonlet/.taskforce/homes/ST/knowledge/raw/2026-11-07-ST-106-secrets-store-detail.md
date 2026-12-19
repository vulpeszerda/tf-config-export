# ST-106 record (2026-11-07)

- **from**: /DV, source: DV-535 (LEADER-556 계열)
- **kind**: record (investigation — 구현 사실)

## facts
- 맥 전체 비밀 토큰 저장소는 `~/.secrets/vault.json`(0600, 폴더 0700), 감사 기록 `~/.secrets/vault-audit.jsonl`. 값은 `secret get NAME`(`~/.local/bin/secret` → 배포 클론 `scripts/secret`)으로 꺼낸다. 집주인은 Moonlet 앱 전체 → 비밀 토큰 화면에서 넣고 바꾼다.
- `~/.secrets`는 그리핀 세션 엔진의 보호 경로(`ccengine/config.py` `protected_dirs` = `~/srv/moonlet/secrets`)에 들지 않는다 — 기존 Moonlet 서버 비밀은 2026-11-07 기준 `~/srv/moonlet/secrets`에 그대로다.

## 처리
- ST-103이 이미 반영한 것은 "Moonlet 전용이 아니라 맥 전체로, 기존 비밀도 옮긴다"는 집주인 결정(UP-214·215, owner-decisions.md)뿐이었다 — 이번 구현 세부(경로·명령·보호 경로 제외)는 새 사실이라 `facts/investigations.md`에 "맥 전체 비밀 토큰 저장소" 절을 새로 추가.
- `knowledge/index.md` raw 목록·태그 표에 추가.
