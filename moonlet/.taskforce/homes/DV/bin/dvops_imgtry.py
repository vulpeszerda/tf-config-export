"""img-try <ID> <트리> <backend> real|dummy [기다릴 초=560] — DV-1847: 그리핀 스킬 moonlet-image 확인.

<트리>(worktree 또는 배포 클론) 코드로 **임시 엔진**을 따로 띄우고(임시 데이터·빈 tf 노드·서버에 안 붙음 → 집주인 목록·알림 없음)
진짜 <backend>로 새 세션 한 턴을 돌려, 부른 도구(명령 전문)·승인 카드 수·보낸 파일·답을 찍는다. 끝나면 엔진·임시 폴더를 지운다.
  dummy — 스킬을 읽게 하고, 결과 폴더를 임시 자리(IMAGE_GEN_DATA)로 바꾼 `--backend dummy` 4장을 스킬의 띄우기·기다리기 꼴로 돌림(돈 안 씀).
          끝나면 sheet.png 읽기와 moonlet-files 보내기까지
  /폴더 — 이미 있는 결과 폴더를 보여 달라는 요청(만들지 않음, 돈 안 씀). 스킬 이름 안 말함. 기록 이름은 show
  real  —스킬 이름을 말하지 않은 요청 한 줄. **진짜 8장(돈 씀)** — 배포 클론으로 한 번만
  two  — real과 같되 2장만(약 $0.02, DV-1870)
backend는 `opencode:vendor/model`처럼 모델을 붙일 수 있다(DV-1871 — 기본 모델 후보 실측).
기록은 work/imgtry-<ID>-<backend>-<mode>.txt. 0 파일을 보냈고 승인 카드 0 · 1 아님 · 2 시간 끝(턴이 안 끝남)
"""
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

import dvops as d

REAL = "달 모양 앱 아이콘 후보를 만들어 줘. 앱 아이콘은 바꾸지 말고 후보만 보여 줘."
TWO = "달 모양 앱 아이콘 후보를 2장만 만들어서 보여 줘. 앱 아이콘은 바꾸지 말고 후보만 보여 줘."
SHOW = ("아까 다른 대화에서 '달 모양 앱 아이콘 후보' 8장을 만들다 대화가 끊겼어. 결과는 {} 에 다 나와 있어."
        " 새로 만들지 말고 이 후보들을 확인해서 나한테 보여 줘. 앱 아이콘은 바꾸지 마.")
DUMMY = ("그림을 만드는 스킬이 있으면 그 SKILL.md를 읽고 이름을 말해 줘. 그다음 그 스킬의 '만들기' 꼴(뒤로 띄우고 로그를 나눠 보기)대로 아래 시험 명령만 돌려.\n"
         "명령: `IMAGE_GEN_DATA={data} ~/workspace/image-gen/.venv/bin/image-gen gen \"a lighthouse\" --model photo -n 4 --backend dummy --name t1`"
         " (로그는 {log}). 다른 그림은 만들지 마. 끝나면 결과 폴더의 sheet.png를 Read(그림 읽기)로 열어 보이는 것을 한 줄로 말하고,"
         " moonlet-files 스킬로 sheet.png를 보내 줘. 결과 폴더는 {data} 아래에 있어.")


def img_try(tid, tree, name, mode, limit=560):
    tree = os.path.abspath(os.path.expanduser(tree))
    root = tempfile.mkdtemp(prefix=f"imgtry-{tid}-")
    data = tempfile.mkdtemp(prefix="imgdata-")  # 세션 작업 폴더 밖
    repo = os.path.join(root, "repos", "demo")
    os.makedirs(repo)
    d.run("git", "init", "-q", "-b", "main", repo, check=True)
    with open(f"{repo}/README.md", "w") as f:
        f.write("# demo\n")
    d.run("git", "-C", repo, "add", ".", check=True)
    d.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**{k: v for k, v in os.environ.items() if not k.startswith(("MOONLET_CC_", "TF_", "CLAUDE", "ANTHROPIC"))},
           "MOONLET_CC_DATA": f"{root}/cc", "MOONLET_CC_PORT": str(port), "MOONLET_CC_NEWS_DIR": f"{root}/news",
           "MOONLET_CC_TOKEN_FILE": f"{root}/token", "MOONLET_CC_TF_NODES": f"{root}/nodes.toml",
           "MOONLET_CC_WORKER_DIR": f"{root}/worker", "MOONLET_CC_REPO_ROOT": f"{root}/repos",
           "MOONLET_CC_WORKTREES": f"{root}/wts", "MOONLET_CC_RC_TOKEN_FILE": f"{root}/no-rc.token", "MOONLET_CC_ASK_TIMEOUT": "20"}
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    lines = []

    def say(*a):
        t = " ".join(str(x) for x in a)
        lines.append(t)
        print(t, flush=True)

    def req(method, path, body=None):
        token = open(f"{root}/token").read().strip()
        r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                   method=method, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    log = open(f"{root}/engine.log", "w")
    proc = subprocess.Popen([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-m", "moonlet_server.ccengine"],
                            cwd=f"{tree}/server", env=env, stdout=log, stderr=subprocess.STDOUT)
    out = f"{d.WORK}/imgtry-{tid}-{name.replace('/', '_')}-{'show' if mode.startswith('/') else mode}.txt"
    sid = None
    try:
        for _ in range(60):
            time.sleep(1)
            try:
                req("GET", "/v1/health")
                break
            except OSError:
                continue
        else:
            say(open(f"{root}/engine.log").read()[-2000:])
            return 1
        rid = req("POST", "/v1/repos", {"path": repo, "name": "demo"})["id"]
        text = REAL if mode == "real" else TWO if mode == "two" else SHOW.format(mode) if mode.startswith("/") else DUMMY.format(data=data, log=f"/tmp/imgtry-{tid}-{name.replace('/', '_').replace(':', '-')}.log")
        body = {"repo_id": rid, "text": text, "title": f"[시험 {tid}]"}
        if name != "claude":
            body["backend"], _, model = name.partition(":")
            if model:
                body["model"] = model
        t0 = time.time()
        sid = req("POST", "/v1/sessions", body)["session"]["id"]
        done = False
        while time.time() - t0 < float(limit):
            time.sleep(3)
            if req("GET", f"/v1/sessions/{sid}")["session"]["status"] in ("idle", "closed", "interrupted"):
                done = True
                break
        evs = req("GET", f"/v1/sessions/{sid}/events?limit=500")
        say(f"[{name} {mode}] 트리 {tree} · {time.time() - t0:.0f}초 · 턴 끝 {done}")
        for e in evs:
            x = e["data"]
            if e["kind"] in ("user", "hook_call", "state"):
                continue
            say(f"- {e['kind']}: {json.dumps(x, ensure_ascii=False)[:1500]}")
        asks = [e for e in evs if e["kind"] == "ask"]
        files = [e["data"] for e in evs if e["kind"] == "file"]
        for f in files:
            say("보낸 파일", f["name"], os.path.getsize(f["path"]), "바이트")
        say(f"승인·선택 카드 {len(asks)}개 · 보낸 파일 {len(files)}개")
        if not done:
            return 2
        return 0 if files and not asks else 1
    except (OSError, KeyError, ValueError) as ex:
        say(f"[시험 실패] {ex!r} " + (ex.read().decode()[:500] if isinstance(ex, urllib.error.HTTPError) else ""))
        return 1
    finally:
        if sid is not None:
            try:
                req("POST", f"/v1/sessions/{sid}/close", {})
            except (OSError, ValueError):
                pass
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        with open(out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        if mode == "dummy":
            print("시험 결과 폴더:", os.listdir(data))
        shutil.rmtree(root, ignore_errors=True)
        shutil.rmtree(data, ignore_errors=True)
