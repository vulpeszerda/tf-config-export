# ST-146 — 그리핀 사진 썸네일 가운데 자르기 · 알파 대기열 말풍선 (source: moonlet.DV-798)

- 그리핀(SDUI·알파 모두) 내 말풍선 사진 썸네일은 120dp 정사각형 가운데 자르기라, 가운데가 흰 세로 폰 캡처를 붙이면 흰 빈 칸처럼 보인다 — 로딩 실패면 흰 칸이 아니라 말풍선 회색이 보인다(시험 GriffinBubbleTest.tallScreenshotThumbnailShowsItsWhiteMiddle)
- 그리핀 알파 대화 데이터 composer.queues = 지금 보내면 대기열로 감(답하는 중). 알파는 이때 보내자마자 띄우는 말풍선을 대화가 아니라 입력창 위 대기열에 둔다(PR #513)
