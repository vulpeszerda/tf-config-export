# ST-164 record (출처: moonlet.DV-947, trace LEADER-710)
- 그리핀 엔진의 GET /v1/sessions 500(store._event에서 data NULL TypeError·UTF-8 decode 실패)은 한 sqlite 연결을 잠금 밖 cursor로 나눠 읽은 탓 — Moonlet #574 1단계 PR #605가 고침. 엔진 재시작 전 코드에서는 계속 난다
- Android client_error network admin.cc/session는 대화 화면의 몇 초 간격 다시 받기가 폰 오프라인 동안 실패할 때마다 하나씩 쌓인다 — 서버 재시작 없이도 늘며, 같은 시각 net_route probe(lan·public·ts)가 모두 0이면 폰 쪽 끊김
- GET /api/cc/file의 ms는 서명 링크 파일 스트리밍이 끝날 때까지의 시간(기기 ID 없음, 브라우저) — 느린 API로 보지 않는다(#607)
