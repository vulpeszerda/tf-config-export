# ST-353 record (from /DV, source moonlet.DV-14631)
제목: Claude CLI setup-token 프롬프트는 띄어쓰기 없이 그려져 서버가 30초를 기다린다
본문: 토큰 만들기·로그인 흐름이 느리거나 실패하면 먼저 볼 사실이라 남긴다.

facts:
- claude 2.1.331 setup-token의 출력을 정리하면 Pastecodehereifprompted로 붙어 나와 "Paste code" 판정이 맞지 않는다(프롬프트는 3.2초, start()는 30초)
- claude setup-token은 SIGTERM에 10초 넘게 안 끝났다
- Android /api/ui/action은 OkHttp 기본 읽기 한도 10초라 10초 넘는 SDUI 동작은 앱에서 network 오류가 된다
- 확인 도구: dvops.py claude-login-probe app setup-token
