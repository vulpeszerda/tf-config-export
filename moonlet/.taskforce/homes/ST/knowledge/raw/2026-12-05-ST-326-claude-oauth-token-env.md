# ST-326 record (from /DV, source moonlet.DV-6918)
제목: Claude 장기 토큰(CLAUDE_CODE_OAUTH_TOKEN)이 Moonlet 자식 프로세스에 안 넘어가는 자리
본문: 장기 토큰 안을 적용할 때 다시 조사하지 않으려고 남긴다.

facts:
- CLI 2.1.331: CLAUDE_CODE_OAUTH_TOKEN이 있으면 refresh 없이 그 값만 씀, setup-token 수명 1년(31536000초), 추론 전용
- Moonlet news/ai.py ENV_KEEP과 ccengine/runner.py build_env(CLAUDE*·ANTHROPIC* 제거)가 이 변수를 지움 - PR 필요
- server.env 값은 os.environ에 안 들어감(config.py 167, issue #824)
- tf runner는 TF_* 만 빼고 엔진 환경을 넘김 - tf 엔진 plist만 바꾸면 됨
