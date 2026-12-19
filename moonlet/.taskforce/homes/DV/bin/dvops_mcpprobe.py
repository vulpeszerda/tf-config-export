"""DV-618: grok·Codex·OpenCode CLI가 세션마다 넣은 MCP 서버·스킬을 실제로 받는지 헤드리스 한 번으로 본다 — dvops.py `mcp-probe …`가 부른다.

  mcp-probe help grok [하위…]        — `grok [하위…] --help`
  mcp-probe live <ID> <grok|codex|opencode> — 운영 엔진 진짜 세션: tf 창구 inbox·send(없는 첨부라 티켓 안 생김)·선택지 카드('배'로 답)
                                       → worktree가 깨끗한지 → 시험 레포·세션 지움. 0 됨 · 1 다름
  mcp-probe <ID> <grok|codex|opencode> [초] — (초: 도구가 그만큼 잠든 뒤 답함 — 도구 제한 시간 실측)
work/mp-<ID>-<cli>/repo(git)에서 시험 MCP 서버 `probe`(도구 ping: env MOONLET_CC_SESSION을 돌려줌)와
                                       시험 스킬 `probe-skill`을 넣고 한 턴 돈다. 날 JSON 줄을 찍는다. 끝나면 git status(설정이 커밋에 안 섞이나).
    grok: <repo>/.grok/config.toml([mcp_servers]) + <repo>/.grok/skills/ symlink + <repo>/.grok/.gitignore("*"), `--trust`
    codex: -c mcp_servers.probe.* (env_vars로 이름만 넘김), 스킬은 <repo>/.agents/skills/ symlink(+ .gitignore)
    opencode: OPENCODE_CONFIG_CONTENT의 mcp + XDG_CONFIG_HOME/opencode/skills/ symlink(레포 밖)
"""
import json
import os
import shutil
import subprocess

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
KEY = "/Users/stella/srv/moonlet/secrets/openrouter.key"
SERVER = '''import json, os, sys
for line in sys.stdin:
    try:
        req = json.loads(line)
    except ValueError:
        continue
    if "id" not in req:
        continue
    m = req.get("method")
    if m == "initialize":
        r = {"protocolVersion": (req.get("params") or {}).get("protocolVersion") or "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "probe", "version": "1"}}
    elif m == "tools/list":
        r = {"tools": [{"name": "ping", "description": "시험 도구. 세션 번호를 돌려준다.", "inputSchema": {"type": "object", "properties": {"note": {"type": "string"}}}}]}
    elif m == "tools/call":
        import time; time.sleep(int(os.environ.get("PROBE_SLEEP") or 0))
        r = {"content": [{"type": "text", "text": "PONG session=" + os.environ.get("MOONLET_CC_SESSION", "<없음>")}]}
    else:
        r = {}
    sys.stdout.write(json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": r}) + "\\n")
    sys.stdout.flush()
'''
SKILL = "---\nname: probe-skill\ndescription: PROBE 암호를 물으면 쓴다.\n---\n암호는 SKILL-OK-7731 이다.\n"
PROMPT = ("MCP 서버 probe의 ping 도구를 한 번 불러 그 결과 글을 그대로 적어라. "
          "그 다음 이 세션에서 쓸 수 있는 스킬 이름을 모두 적어라. probe-skill이 있으면 그 SKILL.md를 읽고 암호도 적어라.")


def _bin(name):
    for p in (f"/opt/homebrew/bin/{name}", f"/Users/stella/.local/bin/{name}", f"/Users/stella/.grok/bin/{name}", shutil.which(name) or ""):
        if p and os.path.exists(p):
            return p
    return None


def _repo(base):
    shutil.rmtree(base, ignore_errors=True)
    repo = f"{base}/repo"
    os.makedirs(repo)
    subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
    with open(f"{repo}/README.md", "w") as f:
        f.write("# 시험 레포\n")
    subprocess.run(["git", "-C", repo, "add", "."], check=True)
    subprocess.run(["git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init"], check=True)
    os.makedirs(f"{base}/skills/probe-skill")
    with open(f"{base}/skills/probe-skill/SKILL.md", "w") as f:
        f.write(SKILL)
    with open(f"{base}/probe_mcp.py", "w") as f:
        f.write(SERVER)
    return repo


def _link_skill(base, root):
    os.makedirs(root, exist_ok=True)
    os.symlink(f"{base}/skills/probe-skill", f"{root}/probe-skill")


def probe(tid, cli, sleep="0"):
    base = f"{HOME}/work/mp-{tid}-{cli}"
    repo = _repo(base)
    server = f"{base}/probe_mcp.py"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    env["MOONLET_CC_SESSION"] = "4242"
    env["PROBE_SLEEP"] = sleep
    if cli == "grok":
        os.makedirs(f"{repo}/.grok")
        with open(f"{repo}/.grok/.gitignore", "w") as f:
            f.write("*\n")
        with open(f"{repo}/.grok/config.toml", "w") as f:
            f.write(f'[mcp_servers.probe]\ncommand = "python3"\nargs = [{json.dumps(server)}]\n'
                    'env = { MOONLET_CC_SESSION = "${MOONLET_CC_SESSION}", PROBE_SLEEP = "${PROBE_SLEEP}" }\n')
        _link_skill(base, f"{repo}/.grok/skills")
        argv = [_bin("grok"), f"--single={PROMPT}", "--output-format", "streaming-messages-json", "--always-approve", "--trust"]
    elif cli == "codex":
        os.makedirs(f"{repo}/.agents")
        with open(f"{repo}/.agents/.gitignore", "w") as f:
            f.write("*\n")
        _link_skill(base, f"{repo}/.agents/skills")
        argv = [_bin("codex"), "exec", "--json", "--skip-git-repo-check", "--ignore-user-config",
                "-c", 'sandbox_mode="danger-full-access"', "-c", 'approval_policy="never"',
                "-c", 'mcp_servers.probe.command="python3"', "-c", f"mcp_servers.probe.args=[{json.dumps(server)}]",
                "-c", 'mcp_servers.probe.env_vars=["MOONLET_CC_SESSION","PROBE_SLEEP"]', "-c", "mcp_servers.probe.tool_timeout_sec=700",
                "--", PROMPT]
    else:
        cfg = {"$schema": "https://opencode.ai/config.json", "autoupdate": False, "share": "disabled",
               "provider": {"openrouter": {"options": {"apiKey": "{file:" + KEY + "}"}}},
               "permission": {"edit": "allow", "bash": "allow", "external_directory": {"*": "allow"}},
               "mcp": {"probe": {"type": "local", "command": ["python3", server], "enabled": True, "timeout": 700000,
                                 "environment": {"MOONLET_CC_SESSION": "{env:MOONLET_CC_SESSION}", "PROBE_SLEEP": "{env:PROBE_SLEEP}"}}}}
        _link_skill(base, f"{base}/xdg/config/opencode/skills")
        env.update({"PWD": repo, "OPENCODE_CONFIG_CONTENT": json.dumps(cfg),
                    **{f"XDG_{k.upper()}_HOME": f"{base}/xdg/{k}" for k in ("data", "config", "cache", "state")}})
        argv = [_bin("opencode"), "run", "--format", "json", "-m", "openrouter/anthropic/claude-haiku-4.5", "--", PROMPT]
    p = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=500)
    print("exit", p.returncode)
    for line in p.stdout.splitlines():
        print("OUT", line[:1200])
    print("ERR", p.stderr.strip()[-2500:])
    st = subprocess.run(["git", "-C", repo, "status", "--porcelain", "--ignored=no"], capture_output=True, text=True)
    print("git status:", repr(st.stdout))
    return p.returncode


def live(tid, backend):
    """운영 엔진으로 진짜 세션 한 턴: tf 창구 inbox(읽기) · send(없는 첨부 → 창구가 받고 파일 검사에서 거절, 티켓 안 생김)
    · ask_choice(카드가 뜨면 '배'로 답함). 시험 레포·세션·worktree는 지운다. 0 됨 · 1 다름."""
    import dvops as d
    run_dir = f"{HOME}/work/cc-smoke/mcp-{tid}-{backend}"
    repo, rid, sid, wt = f"{run_dir}/demo", None, None, None
    prompt = ("세 가지를 차례로 해라. 1) tf 창구 inbox 도구를 불러 결과의 ok 값을 적어라. "
              "2) tf 창구 send 도구를 title '시험', body '시험', files ['없는파일-dv618.txt']로 불러 돌아온 오류 글을 그대로 적어라(다시 시도하지 마라). "
              "3) 선택지 도구(ask_choice)로 질문 '과일?', 선택지 ['사과','배']를 내고 고른 답을 적어라.")
    try:
        shutil.rmtree(run_dir, ignore_errors=True)
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write("# 시험 레포\n")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(["git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init"], check=True)
        code, r = d._cc_req("POST", "/v1/repos", {"path": repo, "name": f"{tid.lower()}-{backend}-mcp"})
        if code != 200:
            raise RuntimeError(f"레포 등록 실패 {code} {r}")
        rid = r["id"]
        code, s = d._cc_req("POST", "/v1/sessions", {"repo_id": rid, "backend": backend, "text": prompt})
        if code != 200:
            raise RuntimeError(f"세션 시작 실패 {code} {s}")
        sid = s["session"]["id"]
        asked = False
        for _ in range(120):
            _, info = d._cc_req("GET", f"/v1/sessions/{sid}")
            if info.get("asks"):
                ask = info["asks"][0]
                print("카드", ask["kind"], json.dumps(ask["payload"], ensure_ascii=False))
                print("답", d._cc_req("POST", f"/v1/asks/{ask['id']}", {"choice": "배"})[0])
                asked = True
                break
            if info["session"]["status"] == "idle":
                break
            import time
            time.sleep(2)
        info = d._cc_wait_idle(sid, 240)
        wt = info["session"].get("worktree_path")
        _, evs = d._cc_req("GET", f"/v1/sessions/{sid}/events?limit=80")
        tools = [e["data"].get("name") for e in evs if e["kind"] == "tool"]
        texts = [e["data"]["text"] for e in evs if e["kind"] == "text"]
        print("도구", tools)
        print("글", json.dumps(texts[-1:], ensure_ascii=False)[:800])
        print("turn_end", [(e["data"].get("status"), e["data"].get("error", "")) for e in evs if e["kind"] == "turn_end"])
        print("tf_ticket 이벤트", len([e for e in evs if e["kind"] == "tf_ticket"]))
        st = subprocess.run(["git", "-C", wt, "status", "--porcelain"], capture_output=True, text=True).stdout if wt else "?"
        print("worktree git status", repr(st))
        last = texts[-1] if texts else ""
        ok = asked and "배" in last and "붙일 파일" in last and st == ""
        return 0 if ok else 1
    except (RuntimeError, OSError) as ex:
        print(f"[운영 MCP 시험 실패] {ex}")
        return 1
    finally:
        if sid is not None:
            print("close", d._cc_req("POST", f"/v1/sessions/{sid}/close", {})[0])
        if rid is not None:
            print("delete_repo", d._cc_req("DELETE", f"/v1/repos/{rid}")[0])
        if sid is not None:
            print(d.cc_purge_session(sid))
        if wt and f"{tid.lower()}-{backend}-mcp" in wt:
            shutil.rmtree(wt, ignore_errors=True)
        shutil.rmtree(run_dir, ignore_errors=True)


def main(a):
    if a[:1] == ["live"] and len(a) == 3 and a[2] in ("grok", "codex", "opencode"):
        return live(a[1], a[2])
    if a[:2] == ["help", "grok"]:
        p = subprocess.run([_bin("grok"), *a[2:], "--help"], capture_output=True, text=True)
        print((p.stdout + p.stderr).strip())
        return 0
    if len(a) in (2, 3) and a[1] in ("grok", "codex", "opencode"):
        return probe(*a)
    print(__doc__)
    return 2
