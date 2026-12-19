# ST-97 (from /DV, record)

- source: DV-514
- facts:
  - GitHub Actions artifact storage quota 초과 뒤, repos/.../actions/artifacts의 total_count(아티팩트 개수)는 재계산 여부와 무관하다 — windows-desktop.yml이 매 빌드 전 delete_msi_artifacts()로 MSI 산출물을 먼저 지워 total_count는 거의 항상 0이라 그 값으로 비워졌으니 풀어도 된다를 판단할 수 없다. 실제로 total_count=0인 상태에서 재시도해도 또 Artifact storage quota has been hit로 실패했다(run 42220712529, DV-514).
  - users/<user>/settings/billing/shared-storage API는 fine-grained PAT의 user scope가 없어 404 Not Found — 실제 사용량(quota) 수치를 조회할 방법이 현재 없다(DV-514).
