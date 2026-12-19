# ST-84 — 그리핀 엔진: 진짜 claude의 백그라운드 작업 멈추기·되울림 동작(DV-466)

- from: /DV, source: DV-466
- kind: record

## facts
- claude -p stream-json 모드에서 stop_task 제어 요청은 먹는다: 그 백그라운드 작업 프로세스가 사라지고 끝 줄이 온다(Claude Code 2.1.281, 2026-11-06 운영 엔진 실측).
- claude는 stop_task로 멈춘 작업 뒤 새 result를 내지 않는다 — 엔진이 stdin을 닫아야 턴이 끝난다.
- 멈춘 작업의 끝 줄은 두 번 오는 것으로 보인다(task_updated status killed 뒤 task_notification) — 같은 task_id 끝 줄은 한 번만 처리해야 한다.
- --replay-user-messages를 주면 첫 메시지와 답 뒤 stdin에 쓴 메시지 모두 isReplay true로 되울려 온다. 답 끝 상태에 쓴 메시지는 약 2초 안에 답을 받았다.
