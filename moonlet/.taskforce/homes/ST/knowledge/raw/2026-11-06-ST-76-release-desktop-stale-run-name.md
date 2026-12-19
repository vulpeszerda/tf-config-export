# ST-76 원천 — release-desktop.sh 예전 실행 이름 충돌 (DV-465)

- from: /DV, kind: record
- source: DV-465

## 받은 그대로
Moonlet `scripts/release-desktop.sh`는 Windows MSI 빌드 GitHub Actions 실행을 이름(`"windows <버전> (<code>)"`)으로 찾는다. 같은 이름의 예전 실행이 남아 있으면 스크립트가 새 실행이 아니라 그 예전 것을 골라 기다린다. 예전 실행이 실패였으면, 지금 새로 올린 빌드가 성공하든 말든 스크립트는 실패로 끝난다.

실측: DV-465 데스크톱 배포 시도에서 실제로 겪음 (run 42145403631).
