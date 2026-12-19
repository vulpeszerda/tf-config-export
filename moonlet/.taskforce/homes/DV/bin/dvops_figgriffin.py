"""DV-1891(LEADER-1092): 그리핀 대화에 그림을 그리게 해 본다 — dvops.py `figure griffin …`이 부른다.
운영 엔진의 그리핀 턴은 끝날 때 집주인 휴대폰에 알림이 가서(서버 cc.py notice_payload) 쓰지 않는다.
대신 배포 클론 코드로 임시 엔진을 따로 띄운다(임시 데이터·빈 tf 노드·죽은 rc 주소, 서버가 안 붙어 알림 없음).
맥락은 운영과 같은 common.md·그리핀 context.md·집주인 공통 common.md(symlink, 읽기만). 사용자 스킬·플러그인·MCP는 안 붙인다.
승인 카드가 뜨면 답하지 않고 그 턴을 멈춘다. 끝나면 엔진을 끄고 폴더째 지운다."""

import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request

import dvops

OWNER_COMMON = "/Users/stella/srv/moonlet/data/cc/worker/common.md"


def ask_all(tid, questions):
    """질문마다 새 그리핀 세션 한 턴. 답 글(머리 줄 포함) 목록."""
    root = os.path.realpath(tempfile.mkdtemp(prefix=f"figgriffin-{tid}-"))
    worker, repo = os.path.join(root, "worker"), os.path.join(root, "demo")
    os.makedirs(worker)
    os.makedirs(repo)
    os.symlink(OWNER_COMMON, os.path.join(worker, "common.md"))
    with open(os.path.join(repo, "README.md"), "w", encoding="utf-8") as f:
        f.write("# 시험 레포\n")
    dvops.run("git", "init", "-q", "-b", "main", repo, check=True)
    dvops.run("git", "-C", repo, "add", ".", check=True)
    dvops.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    token = os.path.join(root, "token")
    env = {**{k: v for k, v in os.environ.items() if not k.startswith(("MOONLET_CC_", "TF_"))},
           "MOONLET_CC_DATA": os.path.join(root, "cc"), "MOONLET_CC_PORT": str(port), "MOONLET_CC_TOKEN_FILE": token,
           "MOONLET_CC_TF_NODES": os.path.join(root, "nodes.toml"), "MOONLET_CC_WORKER_DIR": worker, "MOONLET_CC_REPO_ROOT": root,
           "MOONLET_CC_WORKTREES": os.path.join(root, "wt"), "MOONLET_CC_NEWS_DIR": os.path.join(root, "news"),
           "MOONLET_CC_RC_URL": "http://127.0.0.1:9", "MOONLET_CC_RC_TOKEN_FILE": os.path.join(root, "no-rc")}
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    log = open(os.path.join(root, "engine.log"), "w")
    proc = subprocess.Popen([uv, "run", "--frozen", "--project", f"{dvops.APP}/server", "python", "-m", "moonlet_server.ccengine"],
                            cwd=f"{dvops.APP}/server", env=env, stdout=log, stderr=subprocess.STDOUT)

    def req(method, path, body=None):
        with open(token, encoding="utf-8") as f:
            t = f.read().strip()
        r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                   method=method, headers={"Authorization": f"Bearer {t}", "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    outs = []
    try:
        for _ in range(60):
            time.sleep(1)
            try:
                req("GET", "/v1/health")
                break
            except OSError:
                continue
        else:
            with open(os.path.join(root, "engine.log"), encoding="utf-8") as f:
                print(f"임시 엔진이 안 뜸\n{f.read()[-2000:]}")
            return outs
        rid = req("POST", "/v1/repos", {"path": repo, "name": f"fig-{tid}"})["id"]
        for q in questions:
            sid = req("POST", "/v1/sessions", {"repo_id": rid, "text": q})["session"]["id"]
            lines = [f"질문: {q}"]
            for _ in range(100):  # 5분까지
                time.sleep(3)
                info = req("GET", f"/v1/sessions/{sid}")
                if info.get("asks"):
                    lines.append(f"승인 카드가 떠서 멈춤: {[a['kind'] for a in info['asks']]}")
                    req("POST", f"/v1/sessions/{sid}/stop", {})
                    break
                if info["session"]["status"] in ("idle", "closed", "interrupted"):
                    break
            for e in req("GET", f"/v1/sessions/{sid}/events?limit=200"):
                d = e["data"]
                if e["kind"] == "turn_start":
                    lines.append(f"모델: {d.get('model')}")
                elif e["kind"] == "tool":
                    lines.append(f"도구: {d.get('name')} {d.get('summary') or ''}")
                elif e["kind"] == "text":
                    lines.append(f"답:\n{d.get('text')}")
                elif e["kind"] == "turn_end":
                    lines.append(f"턴 끝: {d.get('status')} {d.get('error') or ''} {d.get('duration_ms')}ms (임시 엔진 세션 {sid})")
            outs.append("\n".join(lines) + "\n")
        return outs
    except (OSError, KeyError, ValueError) as ex:
        print(f"[그리핀 그림 시험 실패] {ex}")
        return outs
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        shutil.rmtree(root, ignore_errors=True)
        print(f"임시 엔진 끔 · 폴더 {'남음' if os.path.exists(root) else '지움'}")
