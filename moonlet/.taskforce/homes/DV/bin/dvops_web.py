"""웹(Wasm) 앱 화면 찍기 — DV-1835. dvops.py web shot <W 폴더> <웹 배포 폴더> <출력 폴더> [--dark] [--size 폭x높이] <단계…>

<웹 배포 폴더>: `build gradle … :apps:web:wasmJsBrowserDevelopmentExecutableDistribution` 결과(work/build/b<n>/client/apps/web/build/dist/wasmJs/developmentExecutable).
work/web-dist/<W 폴더>에 복사해 쓴다. `-`면 앞에 복사해 둔 것을 그대로 쓴다.
시험 서버(W의 scripts/android-shot-server.py, 8791 — 에뮬레이터 찍기와 같은 잠금) + http://localhost:8080 + 헤드리스 Chrome(CDP).
단계: shot:<이름> · click:x:y · type:<글> · key:<Enter|Tab> · wait:<초> · wheel:x:y:dy · move:x:y · server:<옛>=<새>(시험 서버 글 한 번 바꿔 띄움, 맨 앞에만)
운영 서버·운영 로그인을 쓰지 않는다(시험 서버의 개발용 로그인). 서버 실행은 uv라 websocket-client는 그때 받는다.
"""
import base64
import fcntl
import functools
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = f"{HOME}/work"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def main(a):
    if len(a) < 5 or a[0] != "shot":
        print(__doc__)
        return 2
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    with open(f"{WORK}/.android-shot.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return subprocess.run([uv, "run", "--no-project", "--with", "websocket-client", "python", os.path.abspath(__file__), *a[1:]], timeout=550).returncode


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm", ".mjs": "text/javascript"}

    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.split("?")[0] in ("/", "/index.html"):
            with open(os.path.join(self.directory, "index.html")) as f:
                html = f.read()
            body = html.replace("<head>", "<head><script>window.MOONLET_API_URL='http://localhost:8791'</script>", 1).encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            super().do_GET()


def run(a):
    import websocket  # uv --with websocket-client

    wt, dist, out, rest = f"{WORK}/wt/{a[0]}", f"{WORK}/web-dist/{a[0]}", os.path.join(HOME, a[2]), a[3:]
    if a[1] != "-":  # 빌드 자리는 다음 빌드가 덮으니 먼저 복사해 둔다
        shutil.rmtree(dist, ignore_errors=True)
        shutil.copytree(os.path.join(HOME, a[1]), dist)
    dark, size = False, "412x860"
    while rest and rest[0].startswith("--"):
        if rest[0] == "--dark":
            dark, rest = True, rest[1:]
        else:
            size, rest = rest[1], rest[2:]
    w, h = map(int, size.split("x"))
    os.makedirs(out, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="webshot.")
    script = f"{wt}/scripts/android-shot-server.py"
    with open(script) as f:
        src = f.read()
    while rest and rest[0].startswith("server:"):
        old, new = rest[0][7:].split("=", 1)
        old, new, rest = old.replace("~", "="), new.replace("~", "="), rest[1:]
        if src.count(old) < 1:
            print(f"시험 서버에 {old!r} 없음")
            return 1
        src = src.replace(old, new, 1)
    src = src.replace("Path(__file__).resolve().parent.parent", f"Path({wt!r})")
    with open(f"{tmp}/server.py", "w") as f:
        f.write(src)
    procs = []
    try:
        env = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
        uv = shutil.which("uv") or "/opt/homebrew/bin/uv"
        log = open(f"{tmp}/server.log", "w")
        procs.append(subprocess.Popen([uv, "run", "python", f"{tmp}/server.py", f"{tmp}/server", "8791", "owner@moonlet.test"],
                                      cwd=f"{wt}/server", env=env, stdout=log, stderr=log))
        if not up("http://localhost:8791/health", 60):
            print(open(f"{tmp}/server.log").read()[-2000:])
            return 1
        web = http.server.ThreadingHTTPServer(("127.0.0.1", 8080), functools.partial(Handler, directory=dist))
        threading.Thread(target=web.serve_forever, daemon=True).start()
        procs.append(subprocess.Popen([CHROME, "--headless=new", "--remote-debugging-port=9333", "--remote-allow-origins=*", f"--user-data-dir={tmp}/p",
                                       "--no-first-run", "--hide-scrollbars", "--enable-unsafe-swiftshader", f"--window-size={w},{h}", "about:blank"],
                                      stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL))
        if not up("http://127.0.0.1:9333/json/version", 30):
            print("Chrome이 안 뜸")
            return 1
        pages = json.load(urllib.request.urlopen("http://127.0.0.1:9333/json"))
        ws = websocket.create_connection(next(p for p in pages if p["type"] == "page")["webSocketDebuggerUrl"], timeout=60, max_size=None)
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

        def mouse(kind, x, y, **kw):
            cdp("Input.dispatchMouseEvent", type=kind, x=x, y=y, **kw)

        cdp("Emulation.setDeviceMetricsOverride", width=w, height=h, deviceScaleFactor=2, mobile=False)
        cdp("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}])
        cdp("Page.navigate", url="http://localhost:8080/")
        time.sleep(12)
        for step in rest:
            op, _, v = step.partition(":")
            if op == "shot":
                png = base64.b64decode(cdp("Page.captureScreenshot", format="png")["data"])
                with open(f"{out}/{v}.png", "wb") as f:
                    f.write(png)
                print(f"{out}/{v}.png")
            elif op == "wait":
                time.sleep(float(v))
            elif op == "click":
                x, y = map(float, v.split(":"))
                mouse("mouseMoved", x, y)
                mouse("mousePressed", x, y, button="left", clickCount=1)
                time.sleep(0.05)
                mouse("mouseReleased", x, y, button="left", clickCount=1)
                time.sleep(1.5)
            elif op == "move":
                x, y = map(float, v.split(":"))
                mouse("mouseMoved", x, y)
                time.sleep(0.5)
            elif op == "wheel":
                x, y, dy = map(float, v.split(":"))
                mouse("mouseWheel", x, y, deltaX=0, deltaY=dy)
                time.sleep(1)
            elif op == "type":
                for ch in v:
                    cdp("Input.dispatchKeyEvent", type="keyDown", text=ch, key=ch)
                    cdp("Input.dispatchKeyEvent", type="keyUp", key=ch)
                time.sleep(0.5)
            elif op == "key":
                code = {"Enter": 13, "Tab": 9}[v]
                cdp("Input.dispatchKeyEvent", type="keyDown", key=v, code=v, windowsVirtualKeyCode=code, **({"text": "\r"} if v == "Enter" else {}))
                cdp("Input.dispatchKeyEvent", type="keyUp", key=v, code=v, windowsVirtualKeyCode=code)
                time.sleep(1)
            else:
                print(f"모르는 단계 {step}")
                return 2
        return 0
    finally:
        for p in procs:
            p.terminate()
        for p in procs:
            try:
                p.wait(10)
            except subprocess.TimeoutExpired:
                p.kill()
        shutil.rmtree(tmp, ignore_errors=True)


def up(url, secs):
    for _ in range(secs * 2):
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except OSError:
            time.sleep(0.5)
    return False


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
