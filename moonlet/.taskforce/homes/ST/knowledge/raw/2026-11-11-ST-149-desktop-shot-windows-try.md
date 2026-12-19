# ST-149 — 데스크톱 Moonlet 실제 창 확인 도구 (source: moonlet.DV-827)

- 데스크톱 Moonlet 실제 창은 집주인 Windows PC(DESKTOP-P6RCEVE)의 Moonlet을 DV의 moonlet-rc로 찍어 볼 수 있다: 배포된 앱은 `python3 bin/dvops.py desktop-shot <ID>`, 머지 전 코드는 `dvops.py windows-try <브랜치>`로 띄운 뒤. PC가 켜져 있고 원격 조종이 허용돼 있어야 하며 사람이 2분 안에 썼으면 기다린다.
- 이 맥미니에서 DV 실행은 macOS `screencapture`를 쓸 수 없다(실행 권한 밖, launchd 실행에 화면 기록 권한도 없음).
- UX 모듈은 moonlet-rc 권한이 없어 데스크톱 실제 창 확인은 DV가 한다.
