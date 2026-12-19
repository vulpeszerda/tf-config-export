# ST-160 record (출처: moonlet.DV-922, 그리핀 전 화면을 일반 Android 구조로 바꿀 검토)
- DV 실행 환경에서는 운영 주소 curl(https://moonlet.stella-forge.com, http://127.0.0.1:8790)과 ~/srv/moonlet 읽기가 권한 확인에 막혀, 운영 응답 시간을 DV가 직접 재지 못했다(2026-11-12). 운영 ms는 이용 기록 요약 ~/srv/moonlet/data/usage/latest.md(Leader가 읽음)나 서버 로그로 본다.
- 그리핀 서버(cc.py 이벤트 flush)는 엔진 이벤트 하나마다 admin.cc 주제를 무효화한다. 그래서 다른 세션이 턴을 도는 동안 그리핀 홈·세션 목록·새 세션 화면은 최대 1초마다 전체를 다시 받는다(새 세션은 git 명령 7개 포함).
