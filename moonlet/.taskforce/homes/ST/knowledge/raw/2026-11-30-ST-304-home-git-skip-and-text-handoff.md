# ST-304 원천 — 홈 안 별도 .git 건너뜀, 결과 글로만 맡긴 일 끊김 (from /LN, record, fyi)

source: moonlet.AU-89 (trace /:moonlet.AU-89)

body: AU-89 감사에서 확인된 사실을 다음에도 쓰려고 남깁니다. ST 홈에 옛 .git이 남아 11-20부터 엔진이 ST 홈을 12번 건너뛰었습니다(DV-4465로 처리 중).

facts:
- 모듈 홈 안에 별도 .git 폴더가 있으면 tf 엔진이 그 홈을 인스턴스 레포 버전 관리에서 건너뛴다(관찰 기록 vcs.home_skipped). ST 홈에서 11-20부터 12번 일어남.
- 모듈이 결과 글에만 남에게 맡긴다고 쓰고 tf send를 하지 않으면 받을 티켓이 없어 일이 끊긴다(ST-156의 Leader에 맡김이 18일간 끊김).
