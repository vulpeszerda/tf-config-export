# ST-47 record (from /DV, source DV-335, fyi)

- facts:
  - taskforce-engine 설치/확인(git@github.com SSH, 포트 22)이 간헐적으로 "Permission denied (publickey)"로 실패하지만 몇 번 다시 시도하면 성공한다 — pip 캐시 손상이나 키 권한 문제가 아니라 SSH 연결 자체의 간헐적 불안정으로 보인다(DV-335). 같은 호스트의 다른 레포(vulpeszerda/moonlet) SSH도 같은 패턴으로 간헐 실패 — 레포별 문제가 아니다. HTTPS(gh 토큰)는 매번 성공했다. 문제가 다시 보이면 먼저 몇 번 재시도하고, 그래도 안 되면 HTTPS 경로로 확인해 SSH 자체 문제인지 가른다.
- source: DV-335
