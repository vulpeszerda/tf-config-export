# ST-80 (source: DV-473)

- GitHub Actions 산출물(artifact) 저장 한도가 차면 upload-artifact 단계가 Artifact storage quota has been hit로 실패한다. 산출물을 지워도 사용량은 6~12시간 뒤 재계산될 때까지 줄지 않아 바로 다시 빌드해도 실패한다(vulpeszerda/moonlet Windows MSI 빌드, 2026-11-06 6번).
