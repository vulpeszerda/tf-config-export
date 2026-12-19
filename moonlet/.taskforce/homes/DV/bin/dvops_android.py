"""Android 헤드리스 에뮬레이터 — DV-596(LEADER-591). dvops.py android <하위 명령>.

DV 실행은 allowed_tools에 adb·emulator·sdkmanager가 없어 SDK를 직접 못 부른다. 이 파일이 정해진 일만 한다.
  probe                       — SDK 안 도구·시스템 이미지·AVD·디스크 여유·adb 기기(읽기 전용)
  sdk-install <패키지...>     — sdkmanager로 패키지 설치(라이선스 yes)
  avd-create <이름> <이미지>  — avdmanager로 AVD 만들기(있으면 그대로)
  shot <worktree 폴더> <args...>
                              — work/wt/<폴더>/scripts/android-shot.sh <args...> 실행(최대 20분)
  finger <worktree 폴더> <출력 폴더>
                              — 에뮬레이터에 지문을 등록하고 지문 창·Keystore 서명을 단계별로 확인(bin/dvops_finger.py, DV-1798)
  stockkey <worktree 폴더> <출력 폴더> [서버 worktree 폴더 — 주면 그 서버로 'PC에서 적고 휴대폰에서 확인' 흐름, DV-1824] [left — 보낸·버린 주문의 값이 입력 칸에 남나, DV-1869 | nova — 서버 자리에 같은 폴더, 주식 홈·종목 [노바] → 대화, DV-2417]
                              — 시험 서버(가짜 토스)까지 띄워 주식 지문 등록·시험·주문을 이어 보기(bin/dvops_stockkey.py, DV-1799)
  kill                        — 떠 있는 에뮬레이터 끄기(adb emu kill)
  frames <mp4> <출력 폴더> [띠 px] — 녹화를 모든 프레임 PNG로 나누고 깜빡임 띠를 찾기(bin/dvops_frames.py, DV-1110)
"""
import os
import shutil
import subprocess
import sys

SDK = os.path.expanduser("~/Library/Android/sdk")
HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = f"{HOME}/work"


def _env():
    from dvops_build import quiet_jvm_env  # android-shot.sh 안의 gradlew도 Dock 앱으로 뜨지 않게(DV-1665)
    e = quiet_jvm_env(dict(os.environ))
    e["ANDROID_HOME"] = e["ANDROID_SDK_ROOT"] = SDK
    e["PATH"] = ":".join([f"{SDK}/platform-tools", f"{SDK}/emulator", f"{SDK}/cmdline-tools/latest/bin", e.get("PATH", "")])
    return e


def _run(cmd, timeout=600, inp=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=_env(), input=inp)
    print((r.stdout + r.stderr).strip()[-4000:])
    return r.returncode


def probe():
    for d in ("", "platform-tools", "emulator", "cmdline-tools", "system-images", "build-tools", "platforms"):
        p = f"{SDK}/{d}"
        print(f"{p}: {sorted(os.listdir(p)) if os.path.isdir(p) else '없음'}")
    si = f"{SDK}/system-images"
    if os.path.isdir(si):
        for root, dirs, files in os.walk(si):
            if "system.img" in files:
                print("이미지:", os.path.relpath(root, si))
    avd = os.path.expanduser("~/.android/avd")
    print(f"{avd}: {sorted(os.listdir(avd)) if os.path.isdir(avd) else '없음'}")
    u = shutil.disk_usage(os.path.expanduser("~"))
    print(f"디스크 여유: {u.free // 2**30}GiB / {u.total // 2**30}GiB")
    print("uname -m:", subprocess.run(["uname", "-m"], capture_output=True, text=True).stdout.strip())
    if os.path.exists(f"{SDK}/platform-tools/adb"):
        _run([f"{SDK}/platform-tools/adb", "devices"], timeout=30)
    if os.path.exists(f"{SDK}/emulator/emulator"):
        _run([f"{SDK}/emulator/emulator", "-version"], timeout=30)
        _run([f"{SDK}/emulator/emulator", "-accel-check"], timeout=30)
    return 0


def _sdkmanager():
    for p in (f"{SDK}/cmdline-tools/latest/bin/sdkmanager",):
        if os.path.exists(p):
            return p
    for root, dirs, files in os.walk(f"{SDK}/cmdline-tools"):
        if "sdkmanager" in files:
            return f"{root}/sdkmanager"
    return None


def sdk_install(pkgs):
    sm = _sdkmanager()
    if not sm:
        print("sdkmanager 없음")
        return 1
    return _run([sm, "--install", *pkgs], timeout=1800, inp="y\n" * 20)


def avd_create(name, image):
    if os.path.isdir(os.path.expanduser(f"~/.android/avd/{name}.avd")):
        print(f"AVD {name} 이미 있음")
        return 0
    sm = _sdkmanager()
    am = os.path.join(os.path.dirname(sm), "avdmanager") if sm else None
    if not am or not os.path.exists(am):
        print("avdmanager 없음")
        return 1
    return _run([am, "create", "avd", "-n", name, "-k", image, "-d", "pixel_6"], timeout=300, inp="no\n")


def shot(folder, args):
    """에뮬레이터(포트 5584)·시험 서버(8791)는 하나뿐 — 나란히 도는 DV 실행이 서로 끄지 않게 잠그고 차례로(DV-662)."""
    import fcntl
    wt = f"{WORK}/wt/{folder}"
    if not os.path.isdir(wt):
        print(f"{wt} 없음")
        return 1
    with open(f"{WORK}/.android-shot.lock", "w") as lock:
        print("==> 에뮬레이터 차례 기다림", flush=True)
        fcntl.flock(lock, fcntl.LOCK_EX)
        return _run(["bash", f"{wt}/scripts/android-shot.sh", *args], timeout=1200)


def kill():
    return _run([f"{SDK}/platform-tools/adb", "emu", "kill"], timeout=60)


def main(a):
    if a == ["probe"]:
        return probe()
    if a[:1] == ["sdk-install"] and len(a) >= 2:
        return sdk_install(a[1:])
    if a[:1] == ["avd-create"] and len(a) == 3:
        return avd_create(a[1], a[2])
    if a[:1] == ["shot"] and len(a) >= 2:
        return shot(a[1], a[2:])
    if a[:1] == ["finger"] and len(a) == 3:
        import fcntl

        import dvops_finger
        with open(f"{WORK}/.android-shot.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return dvops_finger.main(f"{WORK}/wt/{a[1]}", a[2])
    if a[:1] == ["stockkey"] and len(a) in (3, 4, 5):
        import fcntl

        import dvops_stockkey
        with open(f"{WORK}/.android-shot.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            return dvops_stockkey.main(f"{WORK}/wt/{a[1]}", a[2], f"{WORK}/wt/{a[3]}" if len(a) >= 4 else None, *a[4:])
    if a == ["kill"]:
        return kill()
    if a[:1] == ["frames"] and len(a) in (3, 4):
        uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
        return _run([uv, "run", "--no-project", "--with", "imageio-ffmpeg", "--with", "pillow", "python",
                     f"{HOME}/bin/dvops_frames.py", *a[1:]], timeout=900)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
