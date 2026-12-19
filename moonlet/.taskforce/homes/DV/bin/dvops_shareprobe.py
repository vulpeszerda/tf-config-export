"""DV-10419(LEADER-1304): 노바 파일 보내기 save_file 운영 실측 — dvops.py `cc-live-share <ID>`가 부른다.

운영 엔진에 시험 노바 대화(소속 nova, 대상 stock, 하네스 도구 = save_file 하나, 모델 haiku)를 열고 진짜 claude 한 턴으로
HTML을 save_file로 보내게 한다 → `file` 이벤트 · 엔진 /v1/sessions/{id}/file 내용 비교
→ 배포 클론 코드로 집주인 앞 서명 링크를 만들어 운영 서버 /api/cc/file을 실제로 받는다(상태·Content-Type·Content-Disposition·CSP만 찍음, 비밀 값은 프로세스 밖으로 안 나감)
→ 시험 세션·outbox를 지운다. 0 통과 · 1 다름.
"""

import json
import os
import shutil
import subprocess
import urllib.parse
import urllib.request

import dvops as d

TOOL = "mcp__moonlet_share__save_file"

LINK_PY = """
import sys, urllib.request
from sqlalchemy import select
from moonlet_server.config import get_settings
from moonlet_server.db import Database
from moonlet_server.models import User
from moonlet_server import cc

sid, path, marker = int(sys.argv[1]), sys.argv[2], sys.argv[3]
settings = get_settings()
with Database(settings.database_url).open() as s:
    owner = s.scalars(select(User.id).where(User.is_owner.is_(True)).order_by(User.id)).first()
url = "http://127.0.0.1:8790" + cc.file_link(settings.jwt_secret, owner, sid, path)
with urllib.request.urlopen(url, timeout=20) as r:
    body = r.read().decode(errors="replace")
    h = r.headers
    print("status", r.status)
    print("content-type", h.get("content-type"))
    print("content-disposition", (h.get("content-disposition") or "").split(";")[0])
    print("csp", h.get("content-security-policy"))
    print("marker", marker in body, "bytes", len(body.encode()))
"""


def main(a):
    if len(a) != 1 or a[0].startswith("-"):
        print(__doc__)
        return 2
    tid = a[0]
    cwd = f"{d.WORK}/cc-smoke/run-{tid}-share"
    marker = f"share-probe-{tid.lower()}-4417"
    html = (f'<!doctype html><html><head><meta name="viewport" content="width=device-width, initial-scale=1"></head>'
            f"<body><h1>결론</h1><p>{marker}</p></body></html>")
    sid = None
    try:
        os.makedirs(cwd, exist_ok=True)
        harness = {"prompt": "너는 Moonlet 노바 시험이다. 시키는 도구 하나만 부르고 짧게 답한다.", "model": "haiku", "cwd": cwd, "tools": [TOOL]}
        text = (f"save_file 도구를 한 번 불러라. name은 dv-share-probe.html, content는 아래 HTML 글 그대로다. 다 되면 '보냄'이라고만 답해.\n\n{html}")
        code, r = d._cc_req("POST", "/v1/sessions", {"backend": "claude", "scope": "nova", "target": "stock", "text": text,
                                                     "title": f"{tid} 파일 보내기 시험", "harness": harness})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {r}")
        sid = r["session"]["id"]
        _, info = d._cc_wait_answering(sid, {})
        code, events = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=200")
        tools = [e["data"].get("name") for e in events if e["kind"] == "tool"]
        files = [e["data"] for e in events if e["kind"] == "file"]
        print(f"세션 {sid} 상태 {info['session']['status']} · 도구 {tools} · file 줄 {[f['name'] for f in files]} · 답 {info['session'].get('last_line')!r}")
        if not files:
            print("결과: file 줄 없음")
            return 1
        path = files[-1]["path"]
        req = urllib.request.Request(f"{d.CC_URL}/v1/sessions/{sid}/file?" + urllib.parse.urlencode({"path": path}),
                                     headers={"Authorization": f"Bearer {d._cc_token()}"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            got = resp.read().decode(errors="replace")
        print(f"엔진 받기: marker {marker in got} · {len(got.encode())}바이트")
        uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
        r2 = subprocess.run([uv, "run", "--frozen", "--project", f"{d.APP}/server", "python", "-c", LINK_PY, str(sid), path, marker],
                            cwd=f"{d.APP}/server", capture_output=True, text=True, timeout=90)
        out = (r2.stdout + r2.stderr).strip()
        print("서버 /api/cc/file(집주인 서명 링크):\n" + out[-1500:])
        ok = (marker in got and "status 200" in out and "content-type text/html; charset=utf-8" in out
              and "content-disposition inline" in out and "csp sandbox" in out and "marker True" in out)
        print("결과:", "통과" if ok else "기대와 다름")
        return 0 if ok else 1
    except (RuntimeError, OSError, KeyError, TypeError, ValueError, subprocess.SubprocessError) as ex:
        print(f"[파일 보내기 실측 실패]\n{ex}")
        return 1
    finally:
        if sid is not None:
            d._cc_req("POST", f"/v1/sessions/{sid}/close")
            print(d.cc_purge_session(sid))
            shutil.rmtree(f"/Users/stella/srv/moonlet/data/cc/outbox/{sid}", ignore_errors=True)
        shutil.rmtree(cwd, ignore_errors=True)
        print(f"정리함: {cwd}")


if __name__ == "__main__":
    import sys
    sys.exit(main(sys.argv[1:]))
