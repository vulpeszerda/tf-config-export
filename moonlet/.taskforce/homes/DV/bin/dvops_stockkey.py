"""에뮬레이터 주식 지문 이어 보기(DV-1799): dvops.py android stockkey <worktree 폴더> <출력 폴더>

임시 worktree(Google 로그인만 가짜로 바꾼 앱 — 커밋하지 않음)의 디버그 APK와 시험 서버(bin/dv1799_server.py, 가짜 토스)를 띄워
서버 명령 stock_key → 앱 지문 창 → 서명 → 서버 확인을 한 번에 본다. 포트 5584·8791, 에뮬레이터는 -read-only.
"""
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

import dvops_finger as f

OWNER = "owner@moonlet.test"
SPORT = 8791
HERE = os.path.dirname(os.path.abspath(__file__))


def plain(s):
    return (s or "").replace("⁠", "")


def find(want):
    for n in f.nodes():
        if want in (plain(n.get("text")), plain(n.get("content-desc")), n.get("class")):
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
            return (x1 + x2) // 2, (y1 + y2) // 2
    return None


def tap(want, wait=30):
    end = time.time() + wait
    while time.time() < end:
        xy = find(want)
        if xy:
            f.sh(f"input tap {xy[0]} {xy[1]}")
            return True
        time.sleep(1)
    print("못 찾음:", want, [plain(w) for w in f.words(f.nodes())][:12], flush=True)
    return False


def pc_flow(out, step, go, field, finger_when_up):
    """PC(API로 흉내)에서 적고 휴대폰 화면이 저절로 바뀌는지, 지문·버리기·2분 지남까지(DV-1824)."""
    def call(path, body, token=None, platform="desktop"):
        headers = {"Content-Type": "application/json", "X-Moonlet-UI": "38", "X-Moonlet-Client": f"{platform}/117/pc-e2e-0001"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(f"http://127.0.0.1:{SPORT}{path}", json.dumps(body).encode(), headers)
        try:
            return 200, json.loads(urllib.request.urlopen(req, timeout=20).read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    code, r = call("/api/auth/dev", {"email": OWNER})
    print("PC 로그인", code, flush=True)
    token = r["access_token"]
    act = lambda route, name, params, form=None, **args: call(  # noqa: E731
        "/api/ui/action", {"route": route, "params": params, "action": name, "args": args, "form": form or {}}, token)

    def pc_draft(qty, price="78000"):
        code, r = act("stock/order", "draft", {"symbol": "000001", "side": "buy"}, {"type": "LIMIT", "qty": qty, "price": price})
        e = r["effects"][0] if code == 200 else r
        print("   PC에서 적음:", code, e.get("type"), e.get("params"), r.get("detail"), flush=True)
        return e.get("params", {}).get("id")

    def pc_sees(order_id):
        code, r = call("/api/ui/screen", {"route": "stock/confirm", "params": {"id": order_id}}, token)
        words = [n.get("label") or n.get("text") for c in r["body"] for n in [c, *c.get("children", [])] if n.get("label") or n.get("text")]
        print("   PC 화면:", words[:9], "refresh", r.get("refresh"), flush=True)
        return r

    f.sh("settings put system screen_off_timeout 600000")
    go("stock/device")
    step("p01-enrolled", lambda: (tap("이 휴대폰 등록하기"), finger_when_up()), 5)
    go("stock")
    step("p02-home-nothing", lambda: None)
    ids = []
    step("p03-home-row-by-itself", lambda: ids.append(pc_draft("3")), 5)
    pc_sees(ids[-1])
    got = pc_sees(ids[-1])
    digest = None
    for name in ("approve_begin", "approve_send"):
        print("   PC가 누름:", name, act("stock/confirm", name, {"id": ids[-1]}, id=int(ids[-1]), digest=digest or "x", ok={"key_id": 1, "sig": "AAAA"}), flush=True)
    step("p04-confirm", lambda: tap("가나전자 매수 3주"))
    step("p05-sent", lambda: (tap("지문으로 매수 1건 보내기"), finger_when_up()), 5)
    pc_sees(ids[-1])
    f.sh("input keyevent KEYCODE_BACK")
    step("p06-second-row", lambda: ids.append(pc_draft("2")), 5)
    step("p07-confirm2", lambda: tap("가나전자 매수 2주"))
    step("p08-thrown-away", lambda: tap("버리기"), 3)
    pc_sees(ids[-1])
    step("p09-item", lambda: tap("가나전자"))
    step("p10-typing", lambda: (tap("매수"), time.sleep(2), field(0, "7"), field(1, "77000")))
    step("p11-typing-kept-after-notice", lambda: ids.append(pc_draft("1")), 6)
    f.sh("input keyevent KEYCODE_BACK")
    go("stock")
    step("p12-row-before-2min", lambda: None)
    time.sleep(125)
    step("p13-row-gone-by-itself", lambda: None)
    pc_sees(ids[-1])
    return got


def left_flow(step, go, field, finger_when_up):
    """보내거나 버린 주문의 값이 입력 칸에 남는지(DV-1869). 매수·매도 보낸 뒤 ②← 로 돌아간 칸 ①새로 연 칸, PC에서 적고 휴대폰에서 버린 뒤."""
    def pc(path, body, token=None):
        headers = {"Content-Type": "application/json", "X-Moonlet-UI": "38", "X-Moonlet-Client": "desktop/117/pc-e2e-0001"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return json.loads(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{SPORT}{path}", json.dumps(body).encode(), headers), timeout=20).read())

    back = lambda: f.sh("input keyevent KEYCODE_BACK")  # noqa: E731

    def seen(name, act, wait=4):
        step(name, act, wait)
        print("   입력 칸:", [plain(n.get("text")) for n in f.nodes() if n.get("class") == "android.widget.EditText"], flush=True)

    f.sh("settings put system screen_off_timeout 600000")
    go("stock/device")
    step("q01-enrolled", lambda: (tap("이 휴대폰 등록하기"), finger_when_up()), 5)
    go("stock")
    for word, qty in (("매수", "3"), ("매도", "2")):
        tag = "buy" if word == "매수" else "sell"
        step(f"q-{tag}-1-item", lambda: tap("가나전자"))
        seen(f"q-{tag}-2-typed", lambda: (tap(word), time.sleep(3), field(0, qty), field(1, "78000")))
        step(f"q-{tag}-3-confirm", lambda: (back(), time.sleep(1), tap("확인 화면 보기")))
        step(f"q-{tag}-4-sent", lambda: (tap(f"지문으로 {word} 1건 보내기"), finger_when_up()), 5)
        seen(f"q-{tag}-5-back-to-input", back)
        step(f"q-{tag}-6-item", back)
        seen(f"q-{tag}-7-new-input", lambda: tap(word))
        seen(f"q-{tag}-8-typed-7-77000", lambda: (field(0, "7"), field(1, "77000")))
        go("stock")
    token = pc("/api/auth/dev", {"email": OWNER})["access_token"]
    step("q-pc-1-row", lambda: pc("/api/ui/action", {"route": "stock/order", "params": {"symbol": "000001", "side": "buy"}, "action": "draft", "args": {},
                                                    "form": {"type": "LIMIT", "qty": "2", "price": "78000"}}, token), 5)
    step("q-pc-2-confirm", lambda: tap("가나전자 매수 2주"))
    step("q-pc-3-thrown-away", lambda: tap("버리기"), 4)
    step("q-pc-4-item", lambda: tap("가나전자"))
    seen("q-pc-5-new-input", lambda: tap("매수"))
    seen("q-pc-6-typed-7-77000", lambda: (field(0, "7"), field(1, "77000")))
    step("q-fix-1-confirm", lambda: (back(), time.sleep(1), tap("확인 화면 보기")))
    seen("q-fix-2-values-kept", lambda: tap("고치기"))


def main(wt, out, server=None, flow="pc"):
    server = server or wt
    os.makedirs(out, exist_ok=True)
    apk = f"{wt}/client/apps/android/build/outputs/apk/production/debug/android-production-debug.apk"
    if not os.path.exists(apk):
        print("APK 없음", apk)
        return 1
    tmp = f"{out}/server-{int(time.time())}"
    log = open(f"{out}/server.log", "w+")
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    srv = subprocess.Popen([uv, "run", "python", f"{HERE}/dv1799_server.py", tmp, str(SPORT), OWNER, f"{server}/server"], cwd=f"{server}/server",
                           stdout=log, stderr=subprocess.STDOUT)
    emu = None

    def lines():
        return open(f"{out}/server.log").read().splitlines()

    try:
        end = time.time() + 90
        while not any("E2E ready" in x for x in lines()):
            if time.time() > end or srv.poll() is not None:
                print("시험 서버가 안 뜸", "\n".join(lines()[-15:]))
                return 1
            time.sleep(1)
        urllib.request.urlopen(f"http://127.0.0.1:{SPORT}/health", timeout=5)
        emu = subprocess.Popen([f.EMU, "-avd", "moonlet_pixel", "-port", str(f.PORT), "-no-window", "-no-audio", "-no-boot-anim", "-no-snapshot",
                                "-read-only", "-gpu", "swiftshader_indirect"], stdout=open(f"{out}/emulator.log", "w"), stderr=subprocess.STDOUT)
        end = time.time() + 300
        while f.sh("getprop sys.boot_completed").strip() != "1":
            if time.time() > end or emu.poll() is not None:
                print("부팅 실패")
                return 1
            time.sleep(3)
        time.sleep(8)
        for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
            f.sh(f"settings put global {k} 0")
        f.sh("pm disable-user --user 0 com.android.vending")
        f.adb("uninstall", f.PKG)
        print(f.adb("install", apk, timeout=180).strip()[-20:])
        f.sh(f"pm grant {f.PKG} android.permission.POST_NOTIFICATIONS")
        f.sh(f"am start -W -n {f.PKG}/{f.PKG}.android.MainActivity")
        tap("android.widget.EditText", 90)
        time.sleep(4)
        f.sh("input keycombination 113 29")
        f.sh("input keyevent KEYCODE_DEL")
        f.sh(f"input text {OWNER}")
        time.sleep(1)
        tap("이메일로 로그인")
        time.sleep(6)
        print("set-pin:", f.sh(f"locksettings set-pin {f.PIN}").strip())
        f.name_count["first"] = 1
        print("지문 1 등록:", f.enroll_finger(out, 1, "first"), "개수", f.count(), flush=True)
        f.sh(f"am start -W -n {f.PKG}/{f.PKG}.android.MainActivity")
        time.sleep(3)
        f.adb("logcat", "-c")

        def step(name, act, wait=4):
            n = len(lines())
            act()
            time.sleep(wait)
            f.shot(out, name)
            new = [x for x in lines()[n:] if "E2E" in x or "stock " in x]
            print(f"== {name}: 화면={[plain(w) for w in f.words(f.nodes())][:9]}", flush=True)
            for x in new:
                print("     ", x[-230:], flush=True)

        def go(route):
            f.sh(f"am start -W -a android.intent.action.VIEW -d moonlet://{route} {f.PKG}")
            time.sleep(3)

        def finger_when_up(i=1):
            end = time.time() + 15
            while not f.prompt_up() and time.time() < end:
                time.sleep(0.5)
            print("   지문 창:", f.prompt_up(), [plain(w) for w in f.words(f.nodes())][:8], flush=True)
            f.shot(out, f"prompt-{int(time.time())}")
            f.finger(i)

        def field(n, text):
            xs = [x for x in f.nodes() if x.get("class") == "android.widget.EditText"]
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", xs[n].get("bounds")))
            f.sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            time.sleep(1.5)
            f.sh(f"input text {text}")
            time.sleep(1)

        if flow == "nova":  # DV-2417: 키 있는 주식 홈 → 앱 바 [노바] → 대화 화면이 열리나(서버 worktree 자리에 같은 폴더를 준다)
            go("stock")
            step("nova-0-home", lambda: None)
            step("nova-1-chat", lambda: print("   노바 누름:", tap("노바에게 묻기")), 6)
            # 키보드가 올라오면 새 대화 안내가 걷힌다(greetingHidesWhileTheKeyboardIsUp) — 내려서 안내를 본다(DV-3745)
            step("nova-1b-chat-greeting", lambda: f.sh("input keyevent KEYCODE_BACK"), 3)
            go("stock")
            step("nova-2-item", lambda: tap("가나전자"))
            step("nova-3-item-chat", lambda: print("   노바 누름:", tap("노바에게 묻기")), 6)
            step("nova-3b-item-chat-greeting", lambda: f.sh("input keyevent KEYCODE_BACK"), 3)
            return 0
        if server != wt:
            if flow == "left":
                left_flow(step, go, field, finger_when_up)
            else:
                pc_flow(out, step, go, field, finger_when_up)
            print("나간 것:", [x[-60:] for x in lines() if "E2E sent" in x], "· 서버 오류 줄:", [x[:200] for x in lines() if "Traceback" in x or " 500 " in x][:5])
            return 0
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
        long64 = re.findall(r"[A-Za-z0-9+/]{80,}", f.adb("logcat", "-d", timeout=120))
        print("앱 로그의 긴 base64(등록 단계 포함):", len(long64), {x[:12] for x in long64})
        secret = [x for x in lines() if re.search(r"[A-Za-z0-9+/]{80,}", x)]
        print("서버 로그의 긴 base64:", len(secret))
        return 0
    finally:
        f.adb("emu", "kill")
        time.sleep(2)
        if emu:
            emu.terminate()
        srv.terminate()
