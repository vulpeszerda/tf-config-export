"""DV-1419: 파일 탐색기(AR-51) 운영 검증 — 배포 클론 서버 코드로 집주인 명의 짧은 토큰을 만들어(출력 안 함) 실제 API를 부른다.

  python3 bin/dvops.py files-check <ID> [대상=server] [MB=20]
    대상 server: 설계 11절 2·3·4단계 — 홈·문서·데스크톱·다운로드 목록 → 시험 폴더에 MB 파일 올리기(8MB 조각) →
                 받기 링크로 받아 크기·sha256 비교 → 이름 바꾸기 → 폴더째 휴지통 → ~/.Trash에 있나 → ~/srv/moonlet 아래 새 폴더 protected →
                 공개 주소로 로그인 없이 targets 401 · 변조 링크 403
    대상 기기 id(또는 호스트 이름): 11절 7단계 — 홈 목록 → MB 파일 올리기 → 받기 → 크기·sha 비교 → 이름 바꾸기 → 휴지통
    대상 targets: 기기 목록·준비 상태(ready·reason)만 찍고 끝(DV-1423, 시험 없음)
  python3 bin/dvops.py files-check wait <초> android=<code> desktop=<code> windows=<code> [기기 id]
    — 배포(latest.json)와 기기 ready를 2분마다 기다림(tf await용, DV-1423). 0 됨 · 1 시간 끝
    두 대상 모두 끝에 admin.remote 화면 '파일 기록'(Record files_log)에 이 실행의 작업이 보이는지 본다(DV-1423)
  종료 0 모두 통과 · 1 하나라도 실패(줄마다 OK/FAIL). 시험 파일은 무작위 바이트, 끝나면 휴지통으로(영구 삭제 없음).
"""

import os
import subprocess
import sys

APP = os.path.expanduser("~/srv/moonlet/app")
PUBLIC = "https://moonlet.stella-forge.com"

CHECK_PY = r'''
import hashlib, json, os, sys, time, urllib.parse
import httpx
from moonlet_server.config import get_settings
from moonlet_server.release_cli import _owner_token

tid, target, mb, public = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
base = "http://127.0.0.1:8790"
c = httpx.Client(base_url=base, headers={"Authorization": f"Bearer {_owner_token(get_settings())}"}, timeout=120)
fails = 0

def line(ok, what, extra=""):
    global fails
    fails += 0 if ok else 1
    print(("OK  " if ok else "FAIL") + f" {what}" + (f" — {extra}" if extra else ""), flush=True)

targets = c.get("/api/files/targets").json()
if target == "targets":  # DV-1423: 기기 준비 상태만 보고 끝(시험 안 함)
    print(json.dumps(targets, ensure_ascii=False, indent=1)); sys.exit(0)
if target != "server":
    match = [t for t in targets if t["id"] == target or t["name"].lower() == target.lower()]
    if not match:
        print("FAIL 대상 없음:", json.dumps(targets, ensure_ascii=False)); sys.exit(1)
    target = match[0]["id"]
    print("대상", json.dumps(match[0], ensure_ascii=False))
    if not match[0]["ready"]:
        sys.exit(1)
else:
    print("targets", json.dumps([(t["id"][:12], t["name"], t["reason"]) for t in targets], ensure_ascii=False))

t0 = time.monotonic()
start = c.get(f"/api/files/{target}/list", params={"path": ""}).json()
line("home" in start, "시작 정보", json.dumps({k: start.get(k) for k in ("home", "sep", "os", "roots", "error", "detail")}, ensure_ascii=False)[:300])
home, sep = start.get("home"), start.get("sep") or "/"
if not home:
    sys.exit(1)
for sub in ("", "Documents", "Desktop", "Downloads"):
    p = home if not sub else home.rstrip(sep) + sep + sub
    t = time.monotonic()
    r = c.get(f"/api/files/{target}/list", params={"path": p})
    d = r.json()
    line(r.status_code == 200, f"목록 {sub or '홈'}", f"{r.status_code} {d.get('total', d.get('error'))}개 {d.get('detail') or ''} {int((time.monotonic()-t)*1000)}ms")

dl = home.rstrip(sep) + sep + "Downloads"
folder = dl + sep + f"moonlet-files-check-{tid}"
r = c.post(f"/api/files/{target}/mkdir", json={"path": folder})
line(r.status_code == 200 or r.json().get("error") == "exists", "새 폴더", f"{r.status_code} {r.text[:120]}")

data = os.urandom(mb * 1024 * 1024)
digest = hashlib.sha256(data).hexdigest()
t = time.monotonic()
r = c.post(f"/api/files/{target}/upload", json={"dir": folder, "name": "check.bin", "size": len(data)})
up = r.json()
if r.status_code != 200:
    line(False, "올리기 시작", r.text[:200]); sys.exit(1)
x, chunk = up["xfer"], up["chunk"]
n = 0
for off in range(0, len(data), chunk):
    pr = c.put(f"/api/files/xfer/{x['id']}", params={"offset": off}, content=data[off:off + chunk])
    n += 1
    if pr.status_code != 200:
        line(False, "조각", pr.text[:200]); break
for _ in range(120):
    x = c.get(f"/api/files/xfer/{x['id']}").json()["xfer"]
    if x["state"] in ("done", "failed", "canceled"):
        break
    time.sleep(1)
line(x["state"] == "done", f"올리기 {mb}MB 조각 {n}개", f"{x['state']} {x.get('error') or ''} {x.get('path')} {time.monotonic()-t:.1f}s")
uploaded = x.get("path") or folder + sep + "check.bin"

t = time.monotonic()
x = c.post(f"/api/files/{target}/download", json={"path": uploaded}).json().get("xfer") or {}
for _ in range(180):
    if x.get("state") in ("ready", "failed", "canceled"):
        break
    time.sleep(1)
    x = c.get(f"/api/files/xfer/{x['id']}").json()["xfer"]
ok = x.get("state") == "ready" and x.get("url")
body = httpx.get(base + x["url"], timeout=120).content if ok else b""
line(ok and len(body) == len(data) and hashlib.sha256(body).hexdigest() == digest, "받기 링크로 받아 크기·sha256 비교",
     f"{x.get('state')} {len(body)}B {time.monotonic()-t:.1f}s")
if ok:
    rng = httpx.get(base + x["url"], headers={"Range": "bytes=100-199"}, timeout=60)
    line(rng.status_code == 206 and rng.content == data[100:200], "이어받기(Range)", str(rng.status_code))
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(x["url"]).query))
    bad = httpx.get(public + "/api/files/dl", params={**q, "sig": "0" * 64}, timeout=30)
    line(bad.status_code == 403, "공개 주소 변조 링크 403", str(bad.status_code))

r = c.post(f"/api/files/{target}/rename", json={"path": uploaded, "name": "check-renamed.bin"})
line(r.status_code == 200, "이름 바꾸기", f"{r.status_code} {r.json().get('name') or r.text[:120]}")
r = c.post(f"/api/files/{target}/trash", json={"paths": [folder]})
tr = r.json()
line(r.status_code == 200 and tr.get("done") == [folder], "폴더째 휴지통", json.dumps(tr, ensure_ascii=False)[:200])

# DV-1423: 지시 6번 "모든 파일 작업을 Record에" — admin.remote 화면 '파일 기록'에 이 실행의 작업이 실제로 보이나
time.sleep(1)
r = c.post("/api/ui/screen", json={"route": "admin.remote"})
dump = json.dumps(r.json(), ensure_ascii=False) if r.status_code == 200 else ""
want = {"새 폴더": f"moonlet-files-check-{tid}", "올리기": "check.bin", "이름 바꾸기": "check-renamed.bin"}
seen = {k: v in dump for k, v in want.items()}
line(r.status_code == 200 and all(seen.values()), "Record 파일 기록(원격 조종 화면)에 보임", f"{r.status_code} {seen}")

if target == "server":
    # ~/.Trash 목록은 macOS가 서버 프로세스에 막아 둔다(permission, DV-1419에서 확인) — 이 프로세스에서 경로만 본다
    line(os.path.exists(home + f"/.Trash/moonlet-files-check-{tid}"), "~/.Trash에 있음", "")
    r = c.post("/api/files/server/mkdir", json={"path": home + "/srv/moonlet/files-check"})
    line(r.status_code == 409 and r.json().get("error") == "protected", "~/srv/moonlet 아래 새 폴더 protected", r.text[:120])
    r = httpx.get(public + "/api/files/targets", timeout=30)
    line(r.status_code == 401, "공개 주소 로그인 없이 targets 401", str(r.status_code))
print(f"끝 실패 {fails} · {time.monotonic()-t0:.1f}s")
sys.exit(1 if fails else 0)
'''


RELEASES = os.path.expanduser("~/srv/moonlet/data/releases")

# DV-14186: 파일 노바 운영 확인용 시험 파일을 맥미니 보통 폴더에 둔다(내 홈은 숨김 폴더 .taskforce 아래라 노바가 늘 안 읽음).
#   files-check nova-put <ID> <Downloads|home> <파일…> — ~/Downloads 또는 ~/ 아래 moonlet-nova-check-<ID>/에 올리기(파일 화면 API, 토큰 출력 안 함)
#   files-check nova-clean <ID>                       — 두 곳의 그 폴더 + 문서/Moonlet 묶음/novatest* 시험 묶음을 휴지통으로(영구 삭제 없음)
PUT_PY = r'''
import json, os, sys, time
import httpx
from moonlet_server.config import get_settings
from moonlet_server.release_cli import _owner_token

mode, tid, where, files = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
c = httpx.Client(base_url="http://127.0.0.1:8790", headers={"Authorization": f"Bearer {_owner_token(get_settings())}"}, timeout=120)
home = os.path.expanduser("~")
name = f"moonlet-nova-check-{tid}"
if mode == "clean":
    # DV-14188: 서류 묶음 시험이 만든 묶음(이름이 novatest로 시작)도 — 집주인 묶음은 건드리지 않는다
    root = f"{home}/Documents/Moonlet 묶음"
    bundles = [f"{root}/{n}" for n in sorted(os.listdir(root)) if n.startswith("novatest")] if os.path.isdir(root) else []
    for d in (f"{home}/Downloads/{name}", f"{home}/{name}", *bundles):
        if os.path.exists(d):
            r = c.post("/api/files/server/trash", json={"paths": [d]})
            print("휴지통", d, r.status_code, r.text[:200])
    if os.path.isdir(root) and not [n for n in os.listdir(root) if n != ".DS_Store"]:  # 시험이 처음 만든 빈 묶음 폴더
        r = c.post("/api/files/server/trash", json={"paths": [root]})
        print("휴지통(빈 묶음 폴더)", root, r.status_code, r.text[:200])
    sys.exit(0)
folder = (f"{home}/Downloads/{name}" if where == "Downloads" else f"{home}/{name}")
r = c.post("/api/files/server/mkdir", json={"path": folder})
print("폴더", folder, r.status_code)
fails = 0
for f in files:
    data = open(f, "rb").read()
    up = c.post("/api/files/server/upload", json={"dir": folder, "name": os.path.basename(f), "size": len(data)}).json()
    x, chunk = up["xfer"], up["chunk"]
    for off in range(0, len(data), chunk):
        c.put(f"/api/files/xfer/{x['id']}", params={"offset": off}, content=data[off:off + chunk])
    for _ in range(60):
        x = c.get(f"/api/files/xfer/{x['id']}").json()["xfer"]
        if x["state"] in ("done", "failed", "canceled"):
            break
        time.sleep(0.5)
    fails += x["state"] != "done"
    print(x["state"], x.get("path"), len(data))
sys.exit(1 if fails else 0)
'''


def _wait(argv: list[str]) -> int:
    """files-check wait <초> <android>=<code> desktop=<code> windows=<code> [기기 id]
    — latest.json version_code가 모두 그 값 이상이 되고(주면) 그 기기가 ready일 때까지 2분마다 본다. 0 됨 · 1 시간 끝(마지막 상태 출력)."""
    import json
    import time
    secs, want, dev = int(argv[0]), {}, None
    for a in argv[1:]:
        if "=" in a:
            k, v = a.split("=", 1)
            want[k] = int(v)
        else:
            dev = a
    end = time.monotonic() + secs
    while True:
        codes = {}
        for p in want:
            with open(f"{RELEASES}/{p}/latest.json") as f:
                codes[p] = json.load(f).get("version_code")
        ok = all((codes[p] or 0) >= v for p, v in want.items())
        state = ""
        if ok and dev:
            out = subprocess.run([sys.executable, os.path.abspath(__file__), "wait-probe", dev], capture_output=True, text=True).stdout
            state = out.strip()[-300:]
            ok = '"ready": true' in out
        if ok or time.monotonic() > end:
            print(time.strftime("%H:%M:%S"), "됨" if ok else "시간 끝", json.dumps(codes), state, flush=True)
            return 0 if ok else 1
        time.sleep(120)


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == "wait":
        return _wait(argv[1:])
    if argv[0] == "wait-probe":  # 기기 하나의 targets 줄만
        import json
        r = subprocess.run([sys.executable, os.path.abspath(__file__), "probe", "targets"], capture_output=True, text=True)
        try:
            ts = json.loads(r.stdout[r.stdout.index("["):])
        except ValueError:
            print(r.stdout[-300:]); return 1
        m = [t for t in ts if t["id"] == argv[1] or t["name"].lower() == argv[1].lower()]
        print(json.dumps(m, ensure_ascii=False)); return 0
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    if argv[0] in ("nova-put", "nova-clean"):  # DV-14186
        mode = argv[0].split("-")[1]
        if (mode == "put" and len(argv) < 4) or len(argv) < 2:
            print(__doc__); return 2
        rest = [argv[1], argv[2] if mode == "put" else "-", *[os.path.abspath(f) for f in argv[3:]]] if mode == "put" else [argv[1], "-"]
        r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", PUT_PY, mode, *rest],
                           cwd=f"{APP}/server", capture_output=True, text=True, timeout=300)
        print(r.stdout.strip())
        if r.returncode and r.stderr.strip():
            print(r.stderr.strip()[-800:])
        return r.returncode
    tid, target, mb = argv[0], (argv[1] if len(argv) > 1 else "server"), (argv[2] if len(argv) > 2 else "20")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", CHECK_PY, tid, target, mb, PUBLIC],
                       cwd=f"{APP}/server", capture_output=True, text=True, timeout=900)
    print(r.stdout.strip())
    if r.returncode and r.stderr.strip():
        print(r.stderr.strip()[-800:])
    return r.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
