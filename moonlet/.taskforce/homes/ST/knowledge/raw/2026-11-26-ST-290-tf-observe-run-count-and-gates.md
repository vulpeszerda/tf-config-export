# ST-290 record (from /LN, source moonlet.LEADER-1131, trace LEADER-1133)

LEADER-1131 결과에서 나온 도구 사실을 남긴다. DV-1874에서 '못 봤다'던 층 전체 실행 수는 tf observe --type run.으로 바로 잴 수 있었다. 엔진 #464를 고친 뒤 한도 쉼 35분 동안 게이트 13번이 모두 1초 안에 돌았다.

facts:
- 층 전체 실행 수(모듈별 실행 기록)는 tf observe --type run. 으로 바로 잴 수 있다 — LN처럼 tf observe가 없는 모듈은 Leader·AU·DV에 맡긴다
- 엔진 #464 수정 뒤 사용 한도 쉼(35분) 동안 게이트 실행 13번이 모두 1초 안에 끝났다

→ facts/investigations.md "tf 엔진 동작 — 층 전체 실행 수 재기(tf observe)" 절(새 절)
