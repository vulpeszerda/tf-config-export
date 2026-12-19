# ST-81 (source: DV-478)

- 2026-11-06 PR #316(DV-473, 다 쓴 MSI 산출물 지우기) 뒤에도 Moonlet Windows MSI 빌드가 actions/upload-artifact에서 Artifact storage quota has been hit로 실패했다(run 42173868862). 한도는 6~12시간마다 다시 계산된다. 이때 release-desktop.sh는 아무것도 게시하지 않고 version.properties도 바꾸지 않는다.
