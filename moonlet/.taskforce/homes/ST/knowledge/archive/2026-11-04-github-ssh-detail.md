# 대체됨 — GitHub SSH 간헐 실패 조사 과정 (2026-11-04 compact, ST-48)

`facts/investigations.md`의 "운영 환경 — GitHub SSH 인증" 절이 아래 3줄을 한 줄로 합치며 이 글로 옮겼다.
문제 발견 → 원인 확인(레포 무관) → 엔진 고침까지의 조사 과정 전문이 필요하면 이 글을 본다.

- GitHub SSH 인증(`git@github.com`, 포트 22)이 간헐적으로 Permission denied(publickey)를 낸다 — 같은 머신·같은 키로 같은 `git ls-remote`를 반복하면 성공/실패가 섞인다(2026-11-04 DV-329 조사 기준 성공률 약 40~60%). 로컬 키·설정·URL 형식(`ssh://` vs scp 축약형) 문제가 아니다. 겪으면 재시도만 하면 대개 성공한다. 엔진 개선 제안은 taskforce-engine#276(DV-329).
- 레포별 문제가 아니다 — 같은 호스트의 다른 레포(vulpeszerda/moonlet) SSH도 같은 패턴으로 간헐 실패한다. HTTPS(gh 토큰)는 매번 성공했다. pip 캐시 손상·키 권한 문제가 아니라 SSH 연결 자체의 간헐적 불안정으로 보인다. 다시 보이면 먼저 몇 번 재시도하고, 그래도 안 되면 HTTPS 경로로 가른다(DV-335).
- taskforce-engine#276은 PR #277(머지 커밋 5293387, 2026-11-04)로 완료됐다 — git ls-remote(engine-upgrade --check)뿐 아니라 pip install git+ssh(실제 업그레이드·되돌리기)까지 5초 간격 3회 재시도를 포함한다. 그 뒤로 설치본을 main으로 force-reinstall 하면 보통 재시도 안에서 성공한다(DV-333).

원본 출처: raw/2026-11-04-ST-43-github-ssh-flaky.md, raw/2026-11-04-ST-46-github-ssh-engine-fix.md, raw/2026-11-04-ST-47-github-ssh-not-repo-specific.md.
