"""에뮬레이터 지문 확인(DV-1798): dvops.py android finger <worktree 폴더> <출력 폴더>

창 없는 에뮬레이터(포트 5584, -read-only라 AVD에 안 남음)에 잠금 번호·지문을 등록하고, 이미 만든 디버그 APK를 깔아
`moonlet://debug/stock-key/<단계>`(임시 확인 코드 StockProbe — 커밋하지 않음)를 열어 지문 창·서명을 본다.
서버는 띄우지 않는다(로그인도 하지 않음). 로그는 태그 StockProbe만 모은다. 단계마다 화면·dumpsys 요약을 출력 폴더에 남긴다.
"""
import os
import re
import subprocess
import time
import xml.etree.ElementTree as ET

SDK = os.path.expanduser("~/Library/Android/sdk")
ADB, EMU = f"{SDK}/platform-tools/adb", f"{SDK}/emulator/emulator"
PORT, SERIAL, PKG, PIN = 5584, "emulator-5584", "com.stellaforge.moonlet", "1111"


def adb(*a, timeout=60):
    r = subprocess.run([ADB, "-s", SERIAL, *a], capture_output=True, timeout=timeout)
    return (r.stdout + r.stderr).decode("utf-8", "replace")


def sh(cmd, timeout=60):
    return adb("shell", cmd, timeout=timeout)


def nodes():
    raw = adb("exec-out", "uiautomator", "dump", "/dev/tty")
    i, j = raw.find("<?xml"), raw.rfind(">")
    try:
        return list(ET.fromstring(raw[i:j + 1]).iter("node"))
    except ET.ParseError:
        return []


def words(ns):
    return [t for n in ns for t in (n.get("text"), n.get("content-desc")) if t]


def tap_any(wants):
    """wants 중 화면에 있는 첫 글자를 누른다. 누른 글자를 돌려준다."""
    ns = nodes()
    for w in wants:
        for n in ns:
            if w.lower() == (n.get("text") or n.get("content-desc") or "").lower():
                x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds")))
                sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
                return w
    return None


def finger(i):
    adb("emu", "finger", "touch", str(i))
    time.sleep(0.6)
    adb("emu", "finger", "remove")
    time.sleep(0.6)


def shot(out, name):
    r = subprocess.run([ADB, "-s", SERIAL, "exec-out", "screencap", "-p"], capture_output=True, timeout=60)
    with open(f"{out}/{name}.png", "wb") as f:
        f.write(r.stdout)


def enroll_finger(out, i, name):
    # 하나라도 등록돼 있으면 FINGERPRINT_ENROLL은 바로 닫힌다 — 설정의 지문 목록에서 더한다
    sh("am start -W -a android.settings.FINGERPRINT_ENROLL" if count() == 0 else "am start -W -a android.settings.FINGERPRINT_SETTINGS")
    time.sleep(3)
    for step in range(30):
        ns = nodes()
        w = words(ns)
        print(f"  [{name} {step}]", w[:8], flush=True)
        if any(n.get("class") == "android.widget.EditText" for n in ns):
            sh(f"input text {PIN}")
            sh("input keyevent KEYCODE_ENTER")
            time.sleep(3)
            continue
        if count() >= name_count[name]:
            tap_any(["Done", "완료"])
            return True
        if tap_any(["I agree", "Agree", "More", "Next", "Start", "Continue", "Done", "Add fingerprint", "Add another fingerprint"]):
            time.sleep(2)
            continue
        finger(i)
    shot(out, f"_{name}-fail")
    return False


name_count = {}


def count():
    m = re.findall(r'"count":\s*(\d+)', sh("dumpsys fingerprint"))
    return max(map(int, m), default=0)


def probe_log():
    return [l.split("StockProbe:", 1)[1].strip() for l in adb("logcat", "-d", "-s", "StockProbe:I").splitlines() if "StockProbe:" in l]


def open_step(step):
    sh(f"am start -W -a android.intent.action.VIEW -d moonlet://debug/stock-key/{step} {PKG}")
    time.sleep(2.5)


def prompt_up():
    return "BiometricPrompt" in sh("dumpsys window windows") or "biometric" in sh("dumpsys window").lower().split("mcurrentfocus", 1)[-1][:200]


def main(wt, out):
    os.makedirs(out, exist_ok=True)
    apk = f"{wt}/client/apps/android/build/outputs/apk/production/debug/android-production-debug.apk"
    if not os.path.exists(apk):
        print("APK 없음", apk)
        return 1
    emu = subprocess.Popen([EMU, "-avd", "moonlet_pixel", "-port", str(PORT), "-no-window", "-no-audio", "-no-boot-anim", "-no-snapshot",
                            "-read-only", "-gpu", "swiftshader_indirect"], stdout=open(f"{out}/emulator.log", "w"), stderr=subprocess.STDOUT)
    try:
        end = time.time() + 300
        while sh("getprop sys.boot_completed").strip() != "1":
            if time.time() > end or emu.poll() is not None:
                print("부팅 실패")
                return 1
            time.sleep(3)
        time.sleep(8)
        for k in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
            sh(f"settings put global {k} 0")
        sh("pm disable-user --user 0 com.android.vending")
        adb("uninstall", PKG)
        print(adb("install", apk, timeout=180).strip()[-40:])
        sh(f"pm grant {PKG} android.permission.POST_NOTIFICATIONS")
        sh(f"am start -W -n {PKG}/{PKG}.android.MainActivity")
        time.sleep(5)

        def step(title, name, act=None, wait=3):
            adb("logcat", "-c")
            open_step(name)
            up = prompt_up()
            shot(out, title)
            if act:
                act()
            time.sleep(wait)
            print(f"== {title}: 지문 창={up} | " + " | ".join(probe_log()), flush=True)

        step("1-no-finger", "enroll")
        print("set-pin:", sh(f"locksettings set-pin {PIN}").strip())
        name_count["first"] = 1
        print("지문 1 등록:", enroll_finger(out, 1, "first"), "개수", count(), flush=True)
        sh(f"am start -W -n {PKG}/{PKG}.android.MainActivity")
        time.sleep(3)
        step("2-enroll-cancel", "enroll", lambda: sh("input keyevent KEYCODE_BACK"))
        step("3-sign-missing", "sign")
        step("4-enroll", "enroll", lambda: finger(1))
        step("5-sign", "sign", lambda: finger(1))
        step("6-sign-wrong-finger-then-right", "sign", lambda: (finger(2), time.sleep(2), print("   틀린 지문 뒤:", probe_log()), finger(1)))
        step("7-sign-background", "sign", lambda: sh("input keyevent KEYCODE_HOME"))
        sh(f"am start -W -n {PKG}/{PKG}.android.MainActivity")
        time.sleep(2)
        step("8-sign-cancel-button", "sign", lambda: (print("   창 글자:", words(nodes())), tap_any(["취소", "Cancel"]) or sh("input keyevent KEYCODE_BACK")))
        step("9-sign-twice", "sign", lambda: (open_step("sign"), finger(1)))
        name_count["second"] = 2
        print("지문 2 등록:", enroll_finger(out, 2, "second"), "개수", count(), flush=True)
        sh(f"am start -W -n {PKG}/{PKG}.android.MainActivity")
        time.sleep(3)
        step("10-sign-after-new-finger", "sign")
        step("11-sign-again", "sign")
        step("12-enroll-again", "enroll", lambda: finger(1))
        step("13-logout", "forget")
        step("14-sign-after-logout", "sign")
        step("15-enroll", "enroll", lambda: finger(1))
        step("16-lockout", "sign", lambda: [finger(3) or time.sleep(1) for _ in range(7)], wait=5)
        step("17-locked", "sign", wait=1)
        for t in (2, 6, 12, 20, 30):
            time.sleep(t)
            print(f"   +{t}초", prompt_up(), words(nodes()), probe_log(), flush=True)
        finger(1)
        time.sleep(3)
        print("   맞는 지문 뒤", probe_log(), words(nodes()))
        # 값이 로그에 남지 않았나: 앱 프로세스 로그에서 서명·인증서로 보이는 긴 base64
        long64 = re.findall(r"[A-Za-z0-9+/]{80,}", adb("logcat", "-d", timeout=120))
        print("로그의 긴 base64:", len(long64))
        return 0
    finally:
        adb("emu", "kill")
        time.sleep(2)
        emu.terminate()
