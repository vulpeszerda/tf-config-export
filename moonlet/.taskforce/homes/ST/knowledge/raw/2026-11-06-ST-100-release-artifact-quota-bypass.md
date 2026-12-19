# ST-100 (from /DV, record)

- source: DV-525
- facts:
  - Moonlet windows-desktop.yml은 DV-525(PR #346)부터 MSI를 Actions artifact가 아니라 draft 릴리스 msi-<run id> 자산으로 넘긴다. 릴리스 자산은 Actions artifact 저장 한도에 들지 않는다. release-desktop.sh가 받은 뒤 draft를 지운다.
  - 브랜치 시험 run 42230080830에서 draft 경로로 MSI 75MB를 받는 데 성공했다. 같은 시각 main의 옛 artifact 방식(run 42230183841)은 upload-artifact 단계에서 한도로 실패했다.
  - 데스크톱은 PR #346부터 Mac(version.properties)·Windows(version-windows.properties)로 버전을 따로 센다. 한쪽이 실패해도 다른 쪽은 게시한다.
