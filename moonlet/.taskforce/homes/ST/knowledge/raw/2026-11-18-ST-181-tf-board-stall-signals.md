# ST-181 record — tf board에 있는·없는 멈춤 판정 신호 (출처 moonlet.DV-1104)

받은 날: 2026-11-18 · 보낸 곳: /DV · trace: /:moonlet.LEADER-879
배경: Moonlet tf 화면의 흐름/멈춤 타일을 배타적인 진행중/멈춤으로 바꾸고 멈춤 기준을 실제 처리 막힘으로 고치며(DV-1104) 확인한 tf board JSON의 사실.

## 받은 사실 (그대로)
- tf board(taskforce ticket board)의 모듈 항목에는 paused·concurrency·backoff_until(종료 코드 75로 쉬는 중일 때만)·backoff_attempt가 있고, 티켓 항목에는 fail_count·run_id가 없다(tf show에는 있음)
- tf 엔진은 실행이 2번째 실패하면 그 티켓을 dropped로 닫는다 — 2회 이상 실패한 열린 티켓은 생기지 않는다
- tf 엔진은 모듈 concurrency 말고도 층 max_concurrency(기본 20)와 기기 전체 Claude 세션 상한(다른 tf·그리핀과 나눠 씀)으로 실행을 줄 세운다. 이 두 값은 board에 없다
- board 맨 위 claude_quota.limited_until은 Claude 사용량 한도가 풀리는 시각(유닉스 초)이다
