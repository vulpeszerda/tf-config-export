"""DV-1818: 주식 지문 이어 보기 도구를 실제 화면으로 바꾸고, 임시 worktree의 Google 로그인만 가짜로 바꾼다(커밋하지 않음)."""
import re
import sys
from pathlib import Path

wt, home = Path(sys.argv[1]), Path(sys.argv[2])
p = wt / "client/apps/android/src/main/kotlin/com/stellaforge/moonlet/android/MoonletApplication.kt"
s = p.read_text()
a = "googleSignIn?.let { g -> { nonce -> g.requestIdToken(nonce) } }"
if a in s:
    fake = ('{ nonce -> com.stellaforge.moonlet.core.auth.GoogleSignInResult.Success("{\\"email\\":\\"owner@moonlet.test\\",\\"email_verified\\":true,'
            '\\"nonce\\":\\"$nonce\\",\\"iat\\":${System.currentTimeMillis() / 1000},\\"azp\\":\\"a\\",\\"aud\\":\\"b\\"}") }')
    p.write_text(s.replace(a, fake))

p = home / "bin/dv1799_server.py"
s = p.read_text()
if "ui_screen(" in s:
    i, j = s.index("import moonlet_server.catalog as catalog"), s.index("import uvicorn")
    s = s[:i] + s[j:]
    i, j = s.index('@ui_screen("stock")'), s.index("broker = FakeBroker()")
    s = s[:i] + s[j:]
    s = s.replace("broker = FakeBroker()", "broker = ScreenBroker()\nbroker.add_mock()\n_answer = broker.answer\n\n\ndef answered(r):\n"
                  "    say(\"sent\", len(broker.sent()), r.url.path.rsplit(\"/\", 1)[-1])\n    return _answer(r)\n\n\nbroker.answer = answered")
    s = s.replace("from test_stock_orders import FakeBroker  # noqa: E402\n", "from stock_fixtures import ScreenBroker, add_listings  # noqa: E402\n")
    s = re.sub(r"from moonlet_server\.ui\.(nodes|registry|screens\.stock) import .*\n", "", s)
    s = s.replace("    app.state.stock = s\n", "    app.state.stock = s\n    add_listings(app)\n")
    s = s.replace("claude_quota.oauth_usage = lambda: None\n", "claude_quota.oauth_usage = lambda: None\nlogging.basicConfig(level=logging.INFO, format=\"%(name)s %(message)s\")\n")
    s = s.replace("import json\nimport os\n", "import json\nimport logging\nimport os\n")
    p.write_text(s)

p = home / "bin/dvops_stockkey.py"
s = p.read_text()
i, j = s.index('        go("stock/device")\n        step("1-enroll-cancel"'), s.index("        long64 = re.findall")
steps = '''        def field(n, text):
            xs = [x for x in f.nodes() if x.get("class") == "android.widget.EditText"]
            x1, y1, x2, y2 = map(int, re.findall(r"\\d+", xs[n].get("bounds")))
            f.sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            time.sleep(1.5)
            f.sh(f"input text {text}")
            time.sleep(1)

        go("stock")
        step("01-home", lambda: None)
        step("02-item", lambda: tap("가나전자"))
        step("03-order-not-enrolled", lambda: tap("매수"))
        step("04-type", lambda: (field(0, "3"), field(1, "78000"), f.shot(out, "04-ime")))
        f.sh("input keyevent KEYCODE_BACK")
        step("05-device", lambda: tap("등록하기"))
        step("06-enroll-cancel", lambda: (tap("이 휴대폰 등록하기"), time.sleep(4), f.shot(out, "06-prompt"), f.sh("input keyevent KEYCODE_BACK")))
        step("07-enrolled", lambda: (tap("이 휴대폰 등록하기"), finger_when_up()), 5)
        step("08-test", lambda: (tap("지문 시험"), finger_when_up()), 5)
        step("09-back-values-kept", lambda: f.sh("input keyevent KEYCODE_BACK"))
        step("10-confirm", lambda: tap("확인 화면 보기"))
        step("11-prompt-cancelled", lambda: (tap("지문으로 매수 1건 보내기"), time.sleep(3), f.shot(out, "11-prompt"), tap("취소", 5)))
        step("12-sent", lambda: (tap("지문으로 매수 1건 보내기"), time.sleep(2), f.finger(2), time.sleep(2), finger_when_up()), 5)
        step("13-orders", lambda: tap("주문 내역 보기"))
        step("14-one", lambda: tap("가나전자 매수 2주"))
        step("15-cancel-confirm", lambda: tap("주문 취소"))
        step("16-cancel-sent", lambda: (tap("지문으로 취소 1건 보내기"), finger_when_up()), 5)
        go("stock")
        step("17-item", lambda: tap("가나전자"))
        step("18-order", lambda: tap("매도"))
        step("19-confirm", lambda: (tap("시장가"), time.sleep(2), field(0, "2"), f.sh("input keyevent KEYCODE_BACK"), time.sleep(1), tap("확인 화면 보기")))
        f.name_count["second"] = 2
        print("지문 2 등록:", f.enroll_finger(out, 2, "second"), "개수", f.count(), flush=True)
        f.sh(f"am start -W -n {f.PKG}/{f.PKG}.android.MainActivity")
        time.sleep(3)
        step("20-after-new-finger", lambda: tap("지문으로 매도 1건 보내기"), 5)
        go("stock/device")
        step("21-device", lambda: None)
'''
s = s[:i] + steps + s[j:]
p.write_text(s)
