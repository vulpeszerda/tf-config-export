"""mobile-shot <html(홈 기준)> <출력.png> [폭=390] — DV-1870. 휴대폰 흉내(CDP mobile=true)로 첫 화면을 찍는다.

capture는 폭을 억지로 맞추지만, 진짜 휴대폰 브라우저는 viewport meta가 없으면 980px로 배치해 줄인다 — 그 차이를 본다.
첫 화면 PNG와 배치 폭(innerWidth·clientWidth)·글자 배율을 찍는다. 네트워크·운영을 쓰지 않는다.
"""
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main(a):
    if len(a) not in (2, 3):
        print(__doc__)
        return 2
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    return subprocess.run([uv, "run", "--no-project", "--with", "websocket-client", "python", os.path.abspath(__file__), *a],
                          timeout=180).returncode


def run(a):
    import websocket

    src, out, w = os.path.join(HOME, a[0]), os.path.join(HOME, a[1]), int(a[2]) if len(a) > 2 else 390
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    tmp = tempfile.mkdtemp(prefix="mobileshot.")
    p = subprocess.Popen([CHROME, "--headless=new", f"--remote-debugging-port={port}", "--remote-allow-origins=*",
                          f"--user-data-dir={tmp}", "--no-first-run", "--hide-scrollbars", "about:blank"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json", timeout=2))
                break
            except OSError:
                time.sleep(0.5)
        else:
            print("Chrome이 안 뜸")
            return 1
        ws = websocket.create_connection(next(x for x in pages if x["type"] == "page")["webSocketDebuggerUrl"], timeout=60)
        seq = 0

        def cdp(method, **params):
            nonlocal seq
            seq += 1
            ws.send(json.dumps({"id": seq, "method": method, "params": params}))
            while True:
                m = json.loads(ws.recv())
                if m.get("id") == seq:
                    if "error" in m:
                        raise RuntimeError(f"{method}: {m['error']}")
                    return m["result"]

        cdp("Emulation.setDeviceMetricsOverride", width=w, height=844, deviceScaleFactor=2, mobile=True)
        cdp("Page.navigate", url=f"file://{src}")
        time.sleep(3)
        js = ("JSON.stringify({layout:document.documentElement.clientWidth,scroll:document.documentElement.scrollWidth,"
              "visual:visualViewport.width,scale:visualViewport.scale,screen:screen.width,"
              "imgs:document.images.length,loaded:[...document.images].filter(i=>i.naturalWidth>0).length,"
              "viewport:!!document.querySelector('meta[name=viewport]')})")
        print(cdp("Runtime.evaluate", expression=js)["result"]["value"])
        with open(out, "wb") as f:
            f.write(base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"]))
        print(out)
        return 0
    finally:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
