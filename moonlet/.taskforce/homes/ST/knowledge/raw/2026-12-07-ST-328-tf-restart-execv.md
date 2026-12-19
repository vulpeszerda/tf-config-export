# ST-328 record (from /DV, source moonlet.DV-7999)
제목: tf restart는 같은 pid로 execv — launchd plist·시작 스크립트를 다시 안 읽는다
본문: 엔진 시작 환경(plist·시작 스크립트)을 바꿀 때 tf restart만으로 반영된다고 착각하지 않게 남긴다.

facts:
- taskforce run은 재시작 요청 시 os.execv(sys.executable, sys.orig_argv)로 같은 pid·같은 환경 변수로 다시 뜬다(cli.py run).
- 그래서 launchd plist 변경이나 시작 스크립트가 넣는 환경 변수(CLAUDE_CODE_OAUTH_TOKEN 등)는 tf restart로 반영되지 않고 launchctl bootout→bootstrap이 필요하다.
- 재시작 순간은 .taskforce/events.jsonl의 engine.restarting 줄로 알 수 있다(그 뒤 1초 안에 engine.started).

관련: moonlet.LEADER-1273 (DV 보고 — 1년 토큰 plist 반영을 놓침)
