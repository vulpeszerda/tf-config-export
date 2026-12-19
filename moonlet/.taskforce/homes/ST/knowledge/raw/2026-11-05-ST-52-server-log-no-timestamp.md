# ST-52 record (2026-11-05)

- **facts**: 운영 서버 로그(`~/Library/Logs/moonlet-server.log`)는 uvicorn 기본 포맷이라 줄마다 시각이 없다 — 과거 특정 분·초에 일어난 일(client_error 등)을 로그만으로 짚어낼 수 없고, 재시작 경계(`Started server process`)로만 가늠해야 한다(DV-366).
- **source**: DV-366

## 처리
- `facts/investigations.md` 16번째 줄(DV-301/303, 같은 로그에 시각이 없다는 사실)에 이미 있던 내용과 중복이라 합쳤다 — DV-366이 더한 것은 "로그 안의 `Started server process` 줄로 재시작 경계를 가늠한다"는 방법뿐.
