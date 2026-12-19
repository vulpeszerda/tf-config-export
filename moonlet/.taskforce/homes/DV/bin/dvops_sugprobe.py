"""sug-probe <ID> [트리=배포 클론] — DV-1467: 임시 엔진(임시 데이터·포트)으로 진짜 claude 세 턴을 돌리고, claude를 감싼 래퍼가
stdout 줄 종류와 시각·stdin 닫힌 시각·--debug-file을 남겨 "추천이 왜 안 실리나"를 본다. 운영 엔진은 안 건드린다.
기록: work/sugprobe-<ID>/ (lines.jsonl · debug-*.log). 0 = 모든 턴에 추천 · 1 = 아님
"""
import glob
import json
import os
import shutil
import socket
import subprocess
import tempfile
import time
import urllib.request

import dvops as d
import dvops_promptsug as ps

WRAP = '''#!/usr/bin/env python3
import json, os, subprocess, sys, threading, time
out = {out!r}
n = time.strftime("%H%M%S") + "-" + str(os.getpid())
p = subprocess.Popen(["/opt/homebrew/bin/claude", *sys.argv[1:], "--debug-file", out + "/debug-" + n + ".log"],
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE)
log = open(out + "/lines.jsonl", "a", buffering=1)
def w(**k):
    log.write(json.dumps({{"run": n, "at": round(time.time(), 2), **k}}, ensure_ascii=False) + "\\n")
w(argv=[a[:120] for a in sys.argv[1:]], env=sorted(k for k in os.environ))
def pump():
    while True:
        c = os.read(0, 65536)
        if not c:
            break
        p.stdin.write(c); p.stdin.flush()
    w(stdin="closed")
    try:
        p.stdin.close()
    except OSError:
        pass
threading.Thread(target=pump, daemon=True).start()
for raw in p.stdout:
    try:
        ev = json.loads(raw)
    except ValueError:
        ev = {{}}
    if ev.get("type") != "stream_event":
        w(type=ev.get("type"), sub=ev.get("subtype"), suggestion=ev.get("suggestion"), parent=ev.get("parent_tool_use_id"),
          rate=ev.get("rate_limit_info"))
    sys.stdout.buffer.write(raw); sys.stdout.buffer.flush()
rc = p.wait()
w(exit=rc)
os._exit(rc)
'''


def main(a):
    if len(a) not in (1, 2) or a[0].startswith("-"):  # `--help`가 진짜 claude 세 턴을 돌렸다(DV-1880)
        print(__doc__)
        return 2
    tid, tree = a[0], os.path.abspath(a[1]) if len(a) == 2 else d.APP
    out = f"{d.WORK}/sugprobe-{tid}"
    out += time.strftime("-%m%d-%H%M%S")  # 앞 기록을 지우지 않는다(DV-1467)
    os.makedirs(out)
    root = tempfile.mkdtemp(prefix=f"sugprobe-{tid}-")
    wrap = os.path.join(root, "claude-wrap.py")
    with open(wrap, "w") as f:
        f.write(WRAP.format(out=out))
    os.chmod(wrap, 0o755)
    repo = os.path.join(root, "demo")
    os.makedirs(repo)
    d.run("git", "init", "-q", "-b", "main", repo, check=True)
    ps._seed(repo)
    d.run("git", "-C", repo, "add", ".", check=True)
    d.run("git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init", check=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {**{k: v for k, v in os.environ.items() if not k.startswith(("MOONLET_CC_", "TF_"))},
           "MOONLET_CC_DATA": os.path.join(root, "cc"), "MOONLET_CC_PORT": str(port),
           "MOONLET_CC_TOKEN_FILE": os.path.join(root, "token"), "MOONLET_CC_TF_NODES": os.path.join(root, "nodes.toml"),
           "MOONLET_CC_WORKER_DIR": os.path.join(root, "worker"), "MOONLET_CC_REPO_ROOT": root,
           "MOONLET_CC_CLAUDE_BIN": wrap}
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    log = open(os.path.join(root, "engine.log"), "w")
    proc = subprocess.Popen([uv, "run", "--frozen", "--project", f"{tree}/server", "python", "-m", "moonlet_server.ccengine"],
                            cwd=f"{tree}/server", env=env, stdout=log, stderr=subprocess.STDOUT)

    def req(method, path, body=None):
        with open(os.path.join(root, "token")) as f:
            token = f.read().strip()
        r = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=json.dumps(body).encode() if body is not None else None,
                                   method=method, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
        with urllib.request.urlopen(r, timeout=30) as resp:
            return json.loads(resp.read() or b"null")

    got = 0
    texts = [ps.TURNS[0], ps.TURNS[1], "고마워. 지금까지 한 일을 한 줄로 정리해줘."]
    try:
        for _ in range(60):
            time.sleep(1)
            try:
                req("GET", "/v1/health")
                break
            except OSError:
                continue
        else:
            with open(os.path.join(root, "engine.log")) as f:
                print(f.read()[-2000:])
            return 1
        rid = req("POST", "/v1/repos", {"path": repo, "name": "demo"})["id"]
        sid = None
        for i, text in enumerate(texts):
            if sid is None:
                sid = req("POST", "/v1/sessions", {"repo_id": rid, "text": text})["session"]["id"]
            else:
                req("POST", f"/v1/sessions/{sid}/messages", {"text": text})
            time.sleep(2)
            end = time.time() + 300
            while time.time() < end:
                info = req("GET", f"/v1/sessions/{sid}")
                for ask in info["asks"]:
                    req("POST", f"/v1/asks/{ask['id']}", {"choice": (ask["payload"].get("choices") or ["main"])[0]})
                if info["session"]["status"] == "idle":
                    break
                time.sleep(0.5)
            sug = info["session"].get("suggestion")
            got += bool(sug)
            print(f"턴 {i + 1}: status={info['session']['status']} 세션 JSON suggestion={sug!r}")
            with open(f"{out}/lines.jsonl") as f:
                rows = [json.loads(ln) for ln in f]
            res = [r["at"] for r in rows if r.get("type") == "result"]
            rate = sorted({f"{r['rate'].get('status')}/{r['rate'].get('rateLimitType')}/{r['rate'].get('utilization')}" for r in rows if r.get("rate")})
            evs = req("GET", f"/v1/sessions/{sid}/events?limit=300")
            evs = [e for e in (evs if isinstance(evs, list) else evs.get("events", [])) if e["kind"] in ("text", "turn_end", "state", "answered")]
            # 화면의 '생각 중'이 풀리는 때(state idle)와 끝 알림의 때(turn_end)가 result 줄보다 얼마나 늦나
            if res:
                print(f"  한도 {rate} · result 줄 기준:", [(e["kind"], (e["data"] or {}).get("status"), round(e["at"] - res[-1], 2)) for e in evs[-6:]])
    except (OSError, KeyError, ValueError) as ex:
        print(f"[시험 실패] {ex}")
    finally:
        proc.terminate()
        try:
            proc.wait(20)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()
        shutil.rmtree(root, ignore_errors=True)
    with open(f"{out}/lines.jsonl") as f:
        for ln in f:
            e = json.loads(ln)
            if "argv" in e:
                print("argv", e["run"], " ".join(e["argv"])[:1500])
            elif e.get("type") in ("result", "prompt_suggestion") or "stdin" in e or "exit" in e:
                print(json.dumps(e, ensure_ascii=False))
    for p in sorted(glob.glob(f"{out}/debug-*.log")):
        with open(p, errors="replace") as f:
            for ln in f:
                if "uggest" in ln:
                    print(os.path.basename(p), ln.rstrip()[:250])
    print(f"추천 {got}/{len(texts)}")
    return 0 if got == len(texts) else 1
