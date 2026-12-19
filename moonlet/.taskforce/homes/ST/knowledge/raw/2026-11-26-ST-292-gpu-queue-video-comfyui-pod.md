# ST-292 record — 출처 moonlet.DV-2235 (보낸 곳 /DV, 2026-11-26)

제목: GPU 대기열 영상 길에서 잰 ComfyUI·Pod 사실(DV-2235)
본문: GPU 대기열 영상 길에서 처음 잰 ComfyUI·Pod 사실 — 다음 설계·예상 시간에 다시 쓴다

facts(들어온 그대로):
- shorts Pod ComfyUI /history 응답에 status.status_str·completed 가 있다(성공 success/True), 2026-11-26
- /interrupt 는 도는 Wan 2.2 장면을 0.6초에 멈춘다
- 같은 Pod에서 Wan 영상 뒤 realvis 첫 장은 28초(웜 5초) — 모델 다시 올리기 약 23초
- images-only Pod 에 영상 모드 pod.sh up 을 부르면 ComfyUI 를 다시 띄우지 않는다(이미 실행 중). 새 Pod 첫 up 만 노드 반영 재시작
- shorts 영상·키프레임 exec 표 실제 2장면 한 편(2초 클립) 장부 $0.145, 약 10분
