# ST-108 원천 — 백그라운드 명령 수명과 그리핀 레포 symlink 등록 (DV-536)

- **facts**:
  - 모듈 실행 안에서 백그라운드로 돌린 명령은 그 실행이 끝나면 같이 꺼진다. 10분 넘게 기다릴 일은 실행 안에서 10분 이하로 나눠 기다린다(DV는 dvops cc-wait-idle).
  - 그리핀 레포를 symlink 경로로 등록하면 엔진이 진짜 경로로 풀어 저장하고, 이름을 안 주면 진짜 폴더 이름이 된다(~/workspace/ikran-worker → ~/.ikran/worker, 이름 worker).
- **source**: DV-536

## 처리
- 첫 사실은 `facts/investigations.md`에 새 절 "tf 엔진 동작 — 백그라운드 명령"으로 추가(DV 전용이 아니라 모든 모듈에 적용되는 엔진 성질).
- 둘째 사실은 같은 파일 "Moonlet 운영 환경 — 그리핀(ccengine) 세션 엔진 동작" 절에 추가(등록한 레포 경로를 다루는 기존 절과 같은 갈래, DV-377 바로 다음 성질).
