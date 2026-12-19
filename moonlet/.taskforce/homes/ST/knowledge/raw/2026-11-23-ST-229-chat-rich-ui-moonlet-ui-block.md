# ST-229: 대화 답 꾸미기(SDUI 리치 UI) — 집주인 결정 (UP-292, UP-293)

출처: moonlet.UP-292, moonlet.UP-293 (설계 moonlet.UX-286 → 결정 요청 moonlet.LEADER-1015, 지시 moonlet.LEADER-1014, 2026-11-23), 보낸 쪽 /Leader

- 형식: 답 글 안 `moonlet-ui` 코드 블록(JSON, `{template,data}` 또는 `{tree}`). 서버 검사기 `ui/chat_ui.py`가 거르고 그린다. 모델은 `check_ui` 도구로 미리 검사한다.
- 대상: 그리핀·tf 모듈 대화·노바·tf 티켓 본문/결과/스레드 모두(UP-292 A, 추천대로).
- 템플릿: card·stats·steps·actions·gallery 다섯 개로 시작(UP-293 — 추천 "네 개, gallery 미룸"과 다름). 기존 사진 보내기와 겹쳐도 사진 묶음 템플릿을 처음부터 둔다.
