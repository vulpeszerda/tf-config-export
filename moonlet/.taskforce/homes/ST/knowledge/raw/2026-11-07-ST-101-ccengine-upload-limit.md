# ST-101 원천 — 그리핀 첨부 업로드 한도는 ccengine runner.py에 있다

- from: /DV (DV-522, LEADER-549 경로)
- 받은 날: 2026-11-07

## 들어온 facts
- 그리핀 첨부 한도 `UPLOAD_MAX`·`CHUNK_MAX`는 tf 엔진이 아니라 Moonlet `server/moonlet_server/ccengine/runner.py`에 있다. PR #345 뒤 파일 하나 500MB, 한 요청 20MB(앱은 8MB 조각으로 `/v1/uploads` → `/v1/uploads/{id}/append`).
- 그리핀 첨부가 세션까지 가는지는 `python3 bin/dvops.py cc-live-video <ID>`(DV 홈)로 휴대폰 없이 운영 세션 엔진에서 확인한다.

## 반영
facts/investigations.md의 "Moonlet 운영 환경 — 그리핀(ccengine) 세션 엔진 동작" 절에 추가.
