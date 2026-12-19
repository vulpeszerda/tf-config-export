# 대체됨 — GitHub Actions artifact storage quota 재발 조사 과정 (2026-11-11 compact, ST-147)

`facts/investigations.md`의 "Moonlet 운영 환경 — 배포 판단 도구(dvops.py)" 절 끝 세 줄을 한 줄로 합치며 이 글로 옮겼다.
Windows MSI 배포가 네 번 실패를 거치며 원인 확인 → 임시 대책(기다리기) → 확인 수단도 막힘 → 근본 대책(경로를 바꿈)까지 간
조사 과정 전문이 필요하면 이 글을 본다.

- GitHub Actions 산출물(artifact) 저장 한도가 차면 upload-artifact 단계가 `Artifact storage quota has been hit`로 실패한다. 산출물을 지워도 사용량은 6~12시간 뒤 재계산될 때까지 줄지 않아 바로 다시 빌드해도 실패한다(vulpeszerda/moonlet Windows MSI 빌드, 2026-11-06, DV-473).
- PR #316(다 쓴 산출물 지우기, DV-473) 머지 직후 재계산 창이 끝나기 전 다시 빌드해 또 실패(run 42173868862, DV-478), 그 뒤 2026-11-06 desktop 1.0.45 배포 시도(run 42207242714)도 같은 오류로 실패(DV-505, 세 번째 재발). 매번 `release-desktop.sh`는 게시 전에 멈춰 `version.properties`·`latest.json`은 그대로 안전했다.
- 세 번째 재발 뒤 DV(`bin/dvops.py`)에 `release-quota-wait` 명령과 `release_due`의 quota 체크를 추가했다(DV-505) — quota 실패를 기록해 두면 재계산 창(기본 12시간)이 지나기 전까지 `release_due`가 desktop을 배포 대상에서 빼, 30분마다 도는 release-batch가 반복 재시도로 CI 자원을 또 쓰지 않는다. 창이 지나면 자동으로 다시 배포 대상에 포함된다.
- `repos/.../actions/artifacts`의 `total_count`(아티팩트 개수)로는 quota가 풀렸는지 판단할 수 없다 — windows-desktop.yml이 매 빌드 전 `delete_msi_artifacts()`로 MSI 산출물을 먼저 지워 `total_count`는 거의 항상 0이고, `total_count=0`인 상태에서 재시도해도 또 실패했다(run 42220712529, DV-514). `users/<user>/settings/billing/shared-storage` API는 fine-grained PAT에 user scope가 없어 404로 막혀 실제 사용량 수치를 조회할 방법이 없었다(DV-514).
- 네 번째 대책(PR #346, DV-525)에서 근본적으로 길을 바꿨다 — windows-desktop.yml이 MSI를 Actions artifact가 아니라 draft 릴리스의 `msi-<run id>` 자산으로 올린다. 릴리스 자산은 Actions artifact 저장 한도에 들지 않으므로 이 경로에서는 quota 문제 자체가 생기지 않는다. `release-desktop.sh`가 draft에서 받은 뒤 draft를 지운다(브랜치 시험 run 42230080830 성공, 같은 시각 main의 옛 artifact 경로 run 42230183841은 여전히 한도로 실패해 대조 확인). 이와 함께 데스크톱 버전을 Mac(`version.properties`)·Windows(`version-windows.properties`)로 나눠 세어, 한쪽이 실패해도 다른 쪽은 게시된다.

원본 출처: raw/2026-11-06-ST-80-artifact-storage-quota.md, raw/2026-11-06-ST-81-artifact-quota-recur.md, raw/2026-11-06-ST-93-artifact-quota-third-recur-fix.md, raw/2026-11-06-ST-97-artifact-quota-total-count-and-billing-api.md, raw/2026-11-06-ST-100-release-artifact-quota-bypass.md.
