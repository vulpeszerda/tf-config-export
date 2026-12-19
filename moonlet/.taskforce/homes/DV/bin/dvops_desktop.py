"""데스크톱 Moonlet 실제 창 캡처(DV-827) — `python3 bin/dvops.py desktop …`.

  probe                — 이 실행에서 창 캡처가 되는지(읽기 전용): GUI 세션·screencapture·창 목록·깔린 Moonlet.app
"""
import os
import shutil
import subprocess

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{HOME}/work/desktop-shot"


def run(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()[:1500]
    except Exception as e:  # noqa: BLE001
        return -1, repr(e)


WINDOWS_SWIFT = r'''
import CoreGraphics
let l = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
for w in l {
  let o = w["kCGWindowOwnerName"] as? String ?? ""
  let n = w["kCGWindowName"] as? String ?? ""
  let id = w["kCGWindowNumber"] as? Int ?? 0
  let layer = w["kCGWindowLayer"] as? Int ?? 0
  let b = w["kCGWindowBounds"] as? [String: Any] ?? [:]
  print("\(id)\t\(layer)\t\(o)\t\(n)\t\(b["Width"] ?? 0)x\(b["Height"] ?? 0)")
}
'''


def probe():
    os.makedirs(OUT, exist_ok=True)
    print("launchctl managername:", run(["launchctl", "managername"]))
    print("console user:", run(["stat", "-f", "%Su", "/dev/console"]))
    print("screencapture:", shutil.which("screencapture"), "swift:", shutil.which("swift"))
    full = f"{OUT}/probe-full.png"
    if os.path.exists(full):
        os.remove(full)
    print("screencapture -x full:", run(["screencapture", "-x", full]))
    print("full size:", os.path.getsize(full) if os.path.exists(full) else None)
    print("sips:", run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", full]) if os.path.exists(full) else "-")
    src = f"{OUT}/windows.swift"
    with open(src, "w") as f:
        f.write(WINDOWS_SWIFT)
    rc, out = run(["swift", src], timeout=120)
    print("windows rc:", rc)
    print(out)
    for p in ["/Applications/Moonlet.app", os.path.expanduser("~/Applications/Moonlet.app")]:
        print(p, os.path.exists(p))
    return 0


def main(a):
    if a == ["probe"]:
        return probe()
    print(__doc__)
    return 2
