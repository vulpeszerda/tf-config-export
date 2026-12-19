# ST-332: 노바 파일 보내기(save_file) 운영 실측 명령

출처: moonlet.DV-10419 (보낸 쪽 /DV, trace LEADER-1304 "노바가 만든 HTML 보고서를 file share 링크로 열 수 있게")

- 노바 파일 보내기 도구는 엔진 MCP moonlet_share의 save_file(name, content) — 대화 outbox에 쓰고 file 줄(📎 [받기])을 낸다(PR #1016, d14e93c)
- [받기] 링크는 대화를 그릴 때마다 새로 서명한 /api/cc/file 10분 링크라 나중에 열어도 된다
- 운영 실측: python3 bin/dvops.py cc-live-share <ID> — 시험 노바 대화 한 턴 → 엔진·서버 링크 받기(200·text/html·inline·sandbox) → 세션·outbox 정리

반영: facts/investigations.md "그리핀(ccengine) 세션 엔진 동작" 절에 한 줄 추가, index.md 태그 줄 추가.
