# ST-183 record — 원격 조종 화면 15초 재조회, 전체·배포 화면이 느린 까닭 (출처 moonlet.DV-1142)

받은 날: 2026-11-18 · 보낸 곳: /DV · trace: /:moonlet.LEADER-710
배경: 이용 요약에 새로 보인 신호(admin.remote 끊김 6회, 새 대화·전체·배포 화면 p95 5~7초)를 DV-1142에서 조사하며 밝힌 사실.

## 받은 사실 (그대로)
- Moonlet 원격 조종 화면(admin.remote, v93~)은 보는 동안 15초마다 다시 받는다 — 폰이 오프라인이면 15초마다 client_error network가 하나씩 쌓인다
- Moonlet 전체 화면(home/all)은 그리핀 상태(cc state)를 함께 읽어, 그리핀 상태 읽기가 느리면 전체 화면도 같은 초에 느려진다(DV-1142)
- Moonlet 배포 상태 화면(home/deploy)은 서버 재시작 직후 대기 목록 캐시가 비어 첫 열기가 git fetch를 기다린다(#708 전까지)
