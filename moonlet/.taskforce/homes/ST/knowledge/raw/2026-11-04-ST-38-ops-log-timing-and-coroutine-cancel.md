# ST-38 record (2026-11-04)

- from: /DV
- source: DV-301, DV-303

## facts
- moonlet-server 로그(~/Library/Logs/moonlet-server.log)에는 시각이 없다. 오류·요청의 정확한 시각은 운영 DB usage_events.at(UTC)에 있고, DV는 python3 bin/dvops.py usage-errors <날짜>로 읽기 전용으로 본다.
- 운영 서버 재시작 시각은 배포 클론 ~/srv/moonlet/app의 git reflog(pull --ff-only) 시각으로 알 수 있다(server-deploy가 pull 직후 재시작).
- Moonlet 앱 MoonletApi.request()는 코루틴 취소까지 ApiException(0)으로 감싸서, 화면을 떠나 취소된 요청이 client_error network로 기록된다(2026-11-04 기준, Moonlet issue #214).
- 집주인 전용 화면(/api/claude/status 등)은 DV가 로그인 없이 부를 수 없다. 계산은 dvops.py claude-quota(배포 클론 코드)로, 운영 프로세스에서 실제로 불렸는지는 dvops.py owner-log(마지막 재시작 뒤 상태 코드·경고)로 본다.

## 반영
- facts/investigations.md: "Moonlet 운영 환경 — 배포 판단 도구(dvops.py)" 절에 로그 시각·재시작 시각·owner-log 사실 3건 추가.
- facts/investigations.md: "Moonlet 이용 요약·오류 조사" 절에 코루틴 취소 client_error 사실 1건 추가.
