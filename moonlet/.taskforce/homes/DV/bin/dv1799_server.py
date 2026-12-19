"""DV-1799 에뮬레이터 이어 보기용 시험 서버(커밋하지 않음). <작업 폴더> <포트> <집주인 이메일> <worktree server 폴더>

가짜 토스(test_stock_orders.FakeBroker)·가짜 Google·칩 증명만 느슨하게 주입한다. 운영 경로·비밀 저장소에 닿지 않는다.
운영과 같은 증명 검사를 먼저 돌려 어느 칸에서 거절되는지와 칸 값(인증서 자체는 아님)을 찍는다.
"""
import asyncio
import base64
import json
import logging
import os
import sys
from functools import partial
from pathlib import Path

work, port, owner, server = Path(sys.argv[1]).resolve(), int(sys.argv[2]), sys.argv[3], Path(sys.argv[4]).resolve()
work.mkdir(parents=True, exist_ok=True)
os.environ["SECRETS_VAULT_FILE"] = str(work / "vault.json")
os.environ["MOONLET_CC_ENGINE_URL"] = "http://127.0.0.1:9"
os.environ["MOONLET_CC_TOKEN_FILE"] = str(work / "no-cc-engine.token")
os.environ["MOONLET_JWT_SECRET"] = "test-only-signing-key-0123456789abcdef"
os.environ["MOONLET_STOCK_KEY"] = ""
os.environ["MOONLET_SENTRY_DSN"] = ""
sys.path[:0] = [str(server), str(server / "tests")]

import uvicorn  # noqa: E402
from test_stock import ID, KEK, SECRET  # noqa: E402
from stock_fixtures import ScreenBroker, add_listings  # noqa: E402

from moonlet_server import claude_quota, main  # noqa: E402
from moonlet_server.config import Settings  # noqa: E402
from moonlet_server.models import User  # noqa: E402
from moonlet_server.stock import StockService, attest  # noqa: E402
from moonlet_server.stock.models import StockApprover  # noqa: E402

claude_quota.oauth_usage = lambda: None
logging.basicConfig(level=logging.INFO, format="%(name)s %(message)s")


def say(*a):
    print("E2E", *a, flush=True)


def lenient(chain, challenge):
    try:
        attest.verify(chain, challenge)
        say("production check: PASS")
    except attest.AttestError as e:
        say("production check refused field=" + e.field)
    certs = attest._load(chain)
    der = attest._extension(certs)
    parts = attest._items(attest._one(der, attest._SEQ))
    soft, hard = attest._Auth(parts[6][2]), attest._Auth(parts[7][2])
    say("certs", len(certs), "versions", attest._num(parts[0][2]), attest._num(parts[2][2]), "levels", attest._num(parts[1][2]), attest._num(parts[3][2]),
        "challenge_ok", parts[4][2] == challenge)
    for name, a in (("soft", soft), ("hard", hard)):
        shown = {}
        for tag in sorted(a._by):
            if tag in (1, 5):
                shown[tag] = a.numbers(tag, "x")
            elif tag in (2, 3, 10, 504, 505, 702):
                shown[tag] = a.number(tag, "x")
            else:
                shown[tag] = "있음"
        say(name, json.dumps(shown, ensure_ascii=False))
    if 709 in soft:
        app = attest._items(attest._one(soft.raw(709, "x", attest._OCTETS), attest._SEQ))
        say("packages", [attest._items(p[2])[0][2].decode() for p in attest._items(app[0][2])],
            "app_cert_is_release", [d[2] == attest.APP_CERT for d in attest._items(app[1][2])])
    for i, (c, issuer) in enumerate(zip(certs, certs[1:])):
        try:
            c.verify_directly_issued_by(issuer)
        except Exception as e:
            say("link", i, type(e).__name__)
    return attest.Attested("TEST", attest._spki(certs[0].public_key()))


class Google:
    def verify(self, token):
        raise AssertionError

    def claims(self, token):
        return json.loads(token)


broker = ScreenBroker()
broker.add_mock()
_answer = broker.answer


def answered(r):
    say("sent", len(broker.sent()), r.url.path.rsplit("/", 1)[-1])
    return _answer(r)


broker.answer = answered
settings = Settings(_env_file=None, owner_email=owner, dev_auth=True, jwt_secret="android-shot-only-0123456789abcdef",
                    database_url=f"sqlite:///{work / 'test.db'}", releases_dir=str(work / "releases"), tf_watch=False, studio_tools="",
                    studio_watch=False, cc_watch=False, release_repo="", news_watch=False)
app = main.create_app(settings, Google())


async def swap():
    while not hasattr(app.state, "files_remote"):
        await asyncio.sleep(0.1)
    s = StockService(settings.model_copy(update={"dev_auth": False, "stock_key": KEK}), app.state.db, broker.transport, verify=lenient)
    with app.state.db.open() as db:
        uid = db.query(User).filter(User.email == owner).one().id
    s.register(uid, ID, SECRET)
    app.state.stock = s
    add_listings(app)
    say("ready")


async def serve():
    srv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    t = asyncio.create_task(swap())
    await srv.serve()
    t.cancel()


_ = (base64, partial, StockApprover)
asyncio.run(serve())
