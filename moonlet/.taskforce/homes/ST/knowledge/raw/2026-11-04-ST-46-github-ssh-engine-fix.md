# ST-46 record (from /DV, source DV-333)

- facts:
  - 엔진 issue taskforce-engine#276(GitHub SSH 인증 간헐적 Permission denied)은 PR #277(머지 커밋 5293387, 2026-11-04)로 완료됐다 — git ls-remote(engine-upgrade --check)뿐 아니라 pip install git+ssh(실제 업그레이드·되돌리기)까지 5초 간격 3회 재시도를 포함한다. 그 뒤로 설치본을 main으로 force-reinstall 하면 보통 재시도 안에서 성공한다(DV-333).
- source: DV-333
