# ST-131 raw — 앱 링크 실패 조사 방법과 그리핀 링크 번호 규칙

출처: moonlet.DV-699(그리핀 대화 안 tf 티켓 번호 링크가 안 열리는 문제 조사·수정), trace `/:LEADER-646`.

## 들어온 사실
- 앱에서 눌러 안 열린 서버 화면은 `~/Library/Logs/moonlet-server.log`의 "ui 화면 거절 route=<route>: <이유>" 줄로 원인을 볼 수 있다(LEADER-684에서 LEADER-1119 없는 티켓 확인).
- 그리핀 글 속 tf 번호 링크는 board의 접두어(인스턴스 접두어 `moonlet.` 뗀 것)와 접두어별 가장 큰 번호로 정한다. 그보다 큰 번호와 다른 인스턴스 접두어(`tftf.X`)는 링크하지 않는다. 접두어 없이 쓴 다른 인스턴스 번호가 moonlet에도 있으면 구별 못 함(PR #463).
- DV 홈 `bin/dvops.py cc-links <ID> <세션> <server 폴더>`로 실제 그리핀 대화를 실제 tf board로 그려 링크 수·열기 결과(새 앱/옛 앱 꼴)를 볼 수 있다(읽기 전용).

## facts 반영
investigations.md에 "Moonlet 운영 환경 — 그리핀 글 속 tf 티켓 번호 링크" 절로 추가.
