# ST-43 record (from /DV, source DV-329)

- facts:
  - GitHub SSH 인증(git@github.com, 포트 22)이 간헐적으로 Permission denied(publickey)를 낸다 — 같은 머신·같은 키로 같은 git ls-remote를 반복하면 성공/실패가 섞인다(2026-11-04 DV-329 조사 기준 성공률 약 40~60%). 로컬 키·설정·URL 형식(ssh:// vs scp 축약형) 문제가 아니다. 겪으면 재시도만 하면 대개 성공한다. 엔진 개선 제안은 taskforce-engine#276.
- source: DV-329
