# ST-93 (source: DV-505)

- GitHub Actions artifact storage quota 초과(DV-473→478→479, 세 번째 재발). 2026-11-06 desktop 1.0.45 배포 시도(run 42207242714)가 Windows MSI artifact 업로드 단계에서 같은 오류로 실패. release-desktop.sh는 게시 전이라 version.properties·latest.json 모두 그대로(안전하게 멈춤).
- DV(bin/dvops.py)에 release-quota-wait 명령과 release_due의 quota 체크를 추가했다(DV-505) — quota 실패를 기록하면 재계산 창(기본 12시간)이 지나기 전까지 release-due가 desktop을 배포 대상에서 빼, release-batch(30분마다)가 반복 재시도로 CI 자원을 또 쓰지 않는다. 창이 지나면 자동으로 다시 배포 대상에 포함.
