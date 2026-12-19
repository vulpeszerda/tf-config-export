# ST-83 — 그리핀 '생각 중' 남음·데스크톱 웹소켓 되풀이 조사에서 밝힌 사실(DV-480)

- from: /DV, source: DV-480
- kind: record, fyi

## facts
- 서버 앱 로그(moonlet-server.log)는 2026-11-06 #327부터 줄 앞에 시각이 붙는다. uvicorn 자체 줄(connection open·접속)은 여전히 시각이 없다.
- 그리핀 엔진 이벤트 시각은 python3 bin/dvops.py cc-events <세션> [개수], 서버가 받은 요청(기기·화면·ms)은 python3 bin/dvops.py requests <시작> <끝>(KST)으로 본다(읽기 전용).
- 웹소켓 로그에서 같은 기기가 연결→(앞 연결)종료를 1~2초마다 되풀이하면 같은 기기 ID의 앱 둘이 서로 밀어내는 것이다(서버 닫기 코드 4000 replaced). 2026-11-06 Windows PC(device 280458f4)에 Moonlet.exe가 둘(같은 초 10:26:19 시작) 떠 있었다.
- 앱의 SDUI 갱신 알림은 순번·재전송이 없어 놓치면 화면이 지난 상태에 머문다. #327부터 그리핀 대화 화면은 턴이 도는 동안 refresh 5초 안전망이 있다.
