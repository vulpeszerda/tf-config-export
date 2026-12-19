# ST-194 — 서버 pytest에서 Sentry를 끄는 자리 (2026-11-18)
출처: moonlet.DV-1169 (보낸 곳 /DV)
- Moonlet 서버 main.py는 import될 때 app = create_app()을 부르고 거기서 init_sentry가 돈다. 그래서 pytest 시험을 모으는 시점에 이미 Sentry가 켜지고, autouse fixture로 env를 바꾸면 너무 늦다. 시험에서 Sentry를 끄는 처리는 server/tests/conftest.py 모듈 맨 위의 os.environ['MOONLET_SENTRY_DSN']=''로 한다(#717, PR #718).

합친 곳: facts/investigations.md "Moonlet 운영 환경 — Sentry(오류 모음 서비스)" 절, pytest 누출 항목 아래.
