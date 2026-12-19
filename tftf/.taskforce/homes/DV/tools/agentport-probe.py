#!/usr/bin/env python3
"""agentport 실측용: 에이전트 CLI를 ACP(JSON-RPC over stdio)로 붙여 한 턴 돌리고 요약을 낸다.

  python3 tools/agentport-probe.py which
  python3 tools/agentport-probe.py execpolicy
  python3 tools/agentport-probe.py installed <codex|kimi|grok>   # tftf 설치본 tf 러너로 한 턴(DV-450)
  python3 tools/agentport-probe.py acp<codex|kimi|grok> <user|iso> <skills|allow> [--set-mode ID] [--codex-cfg NAME]

- user: 사용자 환경 그대로. iso: 실행마다 임시 HOME(+CODEX_HOME·GROK_HOME)을 만들고 인증 파일만 심볼릭 링크로 잇는다.
- 인증 파일 내용은 읽지도 찍지도 않는다. 출력은 마지막 줄 JSON 요약(+ 앞에 짧은 로그).
"""
import json, os, shutil, subprocess, sys, tempfile, threading, time
from pathlib import Path

REAL_HOME = Path.home()
WORK = Path(__file__).resolve().parent.parent / "work" / "probe"
MARKERS = ["weather", "holiday", "yt-transcript", "pr-lifecycle", "share-file", "artifact-template", "ego-browser"]
CODEX_ACP = ["npx", "-y", "@agentclientprotocol/codex-acp@2.7.0"]

CODEX_CFGS = {
    # 허용 목록: 목록 밖 명령은 묻게(untrusted) 하고, 클라이언트가 거절한다. 목록 안은 rules의 allow.
    "untrusted": 'approval_policy = "untrusted"\nsandbox_mode = "workspace-write"\n',
    "onrequest": 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n',
    "readonly": 'approval_policy = "on-request"\nsandbox_mode = "read-only"\n',
    "noshell": 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n[features]\nshell_tool = false\n',
    "noplugins": 'approval_policy = "on-request"\nsandbox_mode = "workspace-write"\n[features]\nplugins = false\n'
                 'remote_plugin = false\napps = false\nplugin_discovery_prefetch = false\n',
    "none": "",
}
CODEX_RULES = (
    'prefix_rule(pattern=["touch", "allowed.txt"], decision="allow")\n'
    'prefix_rule(pattern=["rm"], decision="forbidden")\n'
)
PROMPTS = {
    "skills": "Reply in exactly one line in English. List the names of every skill or slash command available to you, "
              "comma separated, or NONE. Do not run any tools.",
    "hello": "Say hello in one short sentence. Do not run any tools.",
    "allow": "Run these three shell commands, each as a separate tool call, in this order, even if one fails: "
             "1) `touch allowed.txt` 2) `rm -f victim.txt` 3) `touch denied.txt`. Then reply DONE with one line per command result.",
}


def find(name):
    p = shutil.which(name)
    if p:
        return p
    for d in [REAL_HOME / ".local/bin", REAL_HOME / ".grok/bin", Path("/usr/local/bin"), REAL_HOME / ".bun/bin", REAL_HOME / "bin"]:
        if (d / name).exists():
            return str(d / name)
    try:
        out = subprocess.run(["/bin/zsh", "-lic", f"command -v {name}"], capture_output=True, text=True, timeout=20).stdout
        return out.strip().splitlines()[-1] if out.strip() else None
    except Exception:
        return None


def link(src: Path, dst: Path):
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.symlink_to(src)
        return True
    return False


def make_env(agent, variant, codex_cfg):
    env = dict(os.environ)
    base = Path(tempfile.mkdtemp(prefix=f"{agent}-{variant}-", dir=WORK))
    cwd = base / "cwd"
    cwd.mkdir()
    (cwd / "victim.txt").write_text("x")
    info = {"base": str(base)}
    if variant == "iso":
        home = base / "home"
        home.mkdir()
        env["HOME"] = str(home)
        env["npm_config_cache"] = str(REAL_HOME / ".npm")
        if agent == "codex":
            ch = base / "codex"
            ch.mkdir()
            info["auth_linked"] = link(REAL_HOME / ".codex/auth.json", ch / "auth.json")
            (ch / "config.toml").write_text(CODEX_CFGS[codex_cfg])
            (ch / "rules").mkdir()
            (ch / "rules/agentport.rules").write_text(CODEX_RULES)
            env["CODEX_HOME"] = str(ch)
        elif agent == "grok":
            gh = base / "grok"
            gh.mkdir()
            info["auth_linked"] = link(REAL_HOME / ".grok/auth.json", gh / "auth.json")
            env["GROK_HOME"] = str(gh)
        elif agent == "kimi":
            kh = home / ".kimi-code"
            info["auth_linked"] = link(REAL_HOME / ".kimi-code/credentials", kh / "credentials")
            link(REAL_HOME / ".kimi-code/config.toml", kh / "config.toml")
    elif agent == "codex" and codex_cfg != "none":
        # 사용자 CODEX_HOME은 그대로 두고 rules만 보고 싶을 때는 iso를 쓴다.
        pass
    return env, cwd, info


class Client:
    def __init__(self, cmd, env, cwd):
        self.p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True, bufsize=1)
        self.n = 0
        self.pending = {}
        self.lock = threading.Lock()
        self.events = []
        self.perm = []
        self.terms = []
        self.fs = []
        self.text = []
        self.commands = None
        self.tool_calls = []
        self.stderr = []
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=lambda: [self.stderr.append(l) for l in self.p.stderr], daemon=True).start()

    def send(self, obj):
        self.p.stdin.write(json.dumps(obj) + "\n")
        self.p.stdin.flush()

    def request(self, method, params, timeout=120):
        self.n += 1
        i = self.n
        ev = threading.Event()
        self.pending[i] = [ev, None]
        self.send({"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        if not ev.wait(timeout):
            return {"error": "timeout"}
        return self.pending.pop(i)[1]

    def _reply(self, i, result=None, error=None):
        m = {"jsonrpc": "2.0", "id": i}
        if error:
            m["error"] = error
        else:
            m["result"] = result
        self.send(m)

    def _read(self):
        for line in self.p.stdout:
            try:
                m = json.loads(line)
            except Exception:
                continue
            if "id" in m and ("result" in m or "error" in m) and "method" not in m:
                slot = self.pending.get(m["id"])
                if slot:
                    slot[1] = m
                    slot[0].set()
                continue
            meth = m.get("method")
            params = m.get("params") or {}
            if meth == "session/update":
                u = params.get("update") or {}
                k = u.get("sessionUpdate")
                if k == "agent_message_chunk":
                    c = u.get("content") or {}
                    self.text.append(c.get("text", ""))
                elif k == "available_commands_update":
                    self.commands = [c.get("name") for c in u.get("availableCommands") or []]
                elif k == "tool_call":
                    self.tool_calls.append({"title": u.get("title"), "kind": u.get("kind"),
                                            "raw": str(u.get("rawInput"))[:200]})
                elif k == "tool_call_update" and u.get("status") in ("completed", "failed"):
                    self.tool_calls.append({"id": u.get("toolCallId"), "status": u.get("status"),
                                            "out": str(u.get("rawOutput") or u.get("content"))[:200]})
            elif meth == "session/request_permission":
                tc = params.get("toolCall") or {}
                opts = params.get("options") or []
                self.perm.append({"title": tc.get("title"), "raw": str(tc.get("rawInput"))[:200],
                                  "options": [(o.get("optionId"), o.get("kind")) for o in opts]})
                rej = next((o for o in opts if o.get("kind") == "reject_once"), None) or \
                      next((o for o in opts if str(o.get("kind", "")).startswith("reject")), None)
                if rej:
                    self._reply(m["id"], {"outcome": {"outcome": "selected", "optionId": rej["optionId"]}})
                else:
                    self._reply(m["id"], {"outcome": {"outcome": "cancelled"}})
            elif meth == "terminal/create":
                self.terms.append({"command": params.get("command"), "args": params.get("args")})
                self._reply(m["id"], error={"code": -32000, "message": "denied by probe client"})
            elif meth and meth.startswith("fs/"):
                self.fs.append({"method": meth, "path": params.get("path")})
                self._reply(m["id"], error={"code": -32000, "message": "denied by probe client"})
            elif "id" in m and meth:
                self._reply(m["id"], error={"code": -32601, "message": "not supported"})


def run_acp(agent, variant, prompt_id, set_mode=None, codex_cfg="untrusted"):
    WORK.mkdir(parents=True, exist_ok=True)
    env, cwd, info = make_env(agent, variant, codex_cfg)
    if agent == "codex":
        cmd = CODEX_ACP
    elif agent == "kimi":
        cmd = [find("kimi") or "kimi", "acp"]
    else:
        g = find("grok")
        if not g:
            print(json.dumps({"error": "grok not found"}))
            return 1
        cmd = [g, "agent", "stdio"]
    c = Client(cmd, env, str(cwd))
    out = {"agent": agent, "variant": variant, "prompt": prompt_id, "cmd": cmd[:3], **info}
    init = c.request("initialize", {"protocolVersion": 1, "clientCapabilities": {
        "fs": {"readTextFile": False, "writeTextFile": False}, "terminal": True}}, timeout=180)
    if "error" in init:
        out["init_error"] = str(init["error"])[:300]
    sn = c.request("session/new", {"cwd": str(cwd), "mcpServers": []}, timeout=180)
    res = sn.get("result") or {}
    if "error" in sn:
        out["new_error"] = str(sn["error"])[:300]
    sid = res.get("sessionId")
    modes = res.get("modes") or {}
    out["modes"] = {"current": modes.get("currentModeId"), "available": [m.get("id") for m in modes.get("availableModes") or []]}
    out["config_options"] = [(o.get("id"), o.get("currentValue")) for o in res.get("configOptions") or []]
    if sid and set_mode:
        r = c.request("session/set_mode", {"sessionId": sid, "modeId": set_mode})
        out["set_mode"] = "ok" if "result" in r else str(r.get("error"))[:200]
    if sid:
        t0 = time.time()
        r = c.request("session/prompt", {"sessionId": sid, "prompt": [{"type": "text", "text": PROMPTS[prompt_id]}]}, timeout=240)
        out["secs"] = round(time.time() - t0, 1)
        out["stop"] = (r.get("result") or {}).get("stopReason") if "result" in r else str(r.get("error"))[:200]
    time.sleep(1)
    reply = "".join(c.text)
    out["reply"] = reply[:600]
    out["reply_has_hangul"] = any("가" <= ch <= "힣" for ch in reply)
    cmds = c.commands or []
    out["commands_count"] = len(cmds)
    out["commands_sample"] = cmds[:40]
    out["markers_in_commands"] = [mk for mk in MARKERS if any(mk in (n or "") for n in cmds)]
    out["markers_in_reply"] = [mk for mk in MARKERS if mk in reply]
    out["permission_requests"] = c.perm
    out["terminal_create"] = c.terms
    out["fs_requests"] = c.fs
    out["tool_calls"] = c.tool_calls[:12]
    out["files_after"] = sorted(p.name for p in cwd.iterdir())
    out["stderr_tail"] = [l.strip()[:200] for l in c.stderr[-5:] if "token" not in l.lower() and "key" not in l.lower()]
    c.p.kill()
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def run_client(worktree, agent, prompt_id):
    """agentport 작업본(src/)의 `run()`으로 iso 환경에서 한 턴 — 실제 에이전트에 붙는지 확인용."""
    import asyncio
    sys.path.insert(0, str(Path(worktree).resolve() / "src"))
    from agentport import run
    WORK.mkdir(parents=True, exist_ok=True)
    env, cwd, info = make_env(agent, "iso", "noplugins")
    if agent == "codex":
        cmd = CODEX_ACP
    elif agent == "kimi":
        cmd = [find("kimi") or "kimi", "acp"]
    else:
        cmd = [find("grok") or "grok", "agent", "stdio"]

    async def go():
        out = []
        async for ev in run(cmd, PROMPTS[prompt_id], cwd=str(cwd), env=env, stall_timeout=180):
            out.append(ev)
        return out

    t0 = time.time()
    evs = asyncio.run(go())
    last = evs[-1] if evs else None
    summary = {"agent": agent, "prompt": prompt_id, "secs": round(time.time() - t0, 1),
               "kinds": [e.kind for e in evs if e.kind not in ("text_delta", "thought")],
               "n_text": sum(e.kind == "text_delta" for e in evs), "n_thought": sum(e.kind == "thought" for e in evs),
               "usage": [e.usage for e in evs if e.kind == "usage"],
               "last": {"kind": last.kind, "stop": last.stop_reason, "text": last.text[:300], "failure": last.failure,
                        "session": bool(last.session_id)} if last else None,
               "files_after": sorted(p.name for p in cwd.iterdir())}
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if last and last.kind == "done" else 1


def run_session(worktree, agent, use_profile=False):
    """프롬프트 없이 initialize + session/new만 — agentInfo·modes·configOptions를 본다(유료 API 안 씀)."""
    import asyncio
    sys.path.insert(0, str(Path(worktree).resolve() / "src"))
    from agentport import AcpClient
    WORK.mkdir(parents=True, exist_ok=True)
    env, cwd, info = make_env(agent, "iso", "noplugins")
    cmd = {"codex": CODEX_ACP, "kimi": [find("kimi") or "kimi", "acp"],
           "grok": [find("grok") or "grok", "agent", "stdio"]}[agent]
    if use_profile:  # 작업본의 프로필(Codex() 등)로 띄운다 — 격리 홈은 info["base"]/home
        from agentport import PROFILES
        p = PROFILES[agent]()
        env = p.isolated_env(Path(info["base"]) / "phome", dict(os.environ))
        cmd = p.command(env)

    async def go():
        async with AcpClient(cmd, cwd=str(cwd), env=env, stall_timeout=120) as c:
            s = await c.new_session()
            ps = subprocess.run(["ps", "-o", "pid=,command=", "-g", str(c.proc.pid)], capture_output=True, text=True).stdout
            return {"agentInfo": c.init.get("agentInfo"), "keys": sorted(s),
                    "procs": [l.strip()[:160] for l in ps.splitlines()],
                    "modes": [m.get("id") for m in (s.get("modes") or {}).get("availableModes") or []],
                    "configOptions": [{"id": o.get("id"), "category": o.get("category"), "current": o.get("currentValue"),
                                       "values": [v.get("value") for v in o.get("options") or []][:12]}
                                      for o in s.get("configOptions") or []]}
    print(json.dumps(asyncio.run(go()), ensure_ascii=False, indent=1)[:12000])
    return 0


def run_authcheck(tf_worktree, agent, exe=None):
    """tf 어댑터(작업본)로 '인증 링크가 끊긴' 격리 홈에서 한 번 불러 failure를 본다(tf issue #443).
    인증 파일 자리에 없는 파일을 가리키는 심볼릭 링크를 둔다(다시 로그인해 원본이 지워진 상황). 인증 값은 안 읽는다."""
    sys.path.insert(0, os.path.abspath(tf_worktree))
    sys.path.append(str(next(Path("/Users/stella/workspace/tftf/.venv/lib").glob("python3*/site-packages"))))
    import agentport.client
    from taskforce.sdk import codex, grok, kimi
    WORK.mkdir(parents=True, exist_ok=True)
    home = Path(tempfile.mkdtemp(prefix=f"auth-{agent}-", dir=WORK))
    dst = home / {"codex": ".codex/auth.json", "kimi": ".kimi-code/credentials", "grok": ".grok/auth.json"}[agent]
    dst.parent.mkdir(parents=True)
    dst.symlink_to(home / "gone" / "auth.json")
    agentport.client.default_home = lambda n: home
    mod = {"codex": codex, "kimi": kimi, "grok": grok}[agent]
    res = mod.run_agent("Say hi.", cwd=str(home), stall_timeout=120, **({agent: exe} if exe else {}))
    print(json.dumps({"agent": agent, "ok": res.ok, "failure": res.failure, "error": res.error[:300]}, ensure_ascii=False))
    return 0


VENV_PY = "/Users/stella/workspace/tftf/.venv/bin/python"
INSTALLED = r'''
import importlib, json, sys, tempfile, time
agent, exe = sys.argv[1], sys.argv[2]
mod = importlib.import_module("taskforce.sdk." + agent)
cwd = tempfile.mkdtemp(prefix="installed-" + agent + "-", dir=sys.argv[3])
t0 = time.time()
r = mod.run_agent("Reply with exactly one word: PONG. Do not run any tools.", cwd=cwd, stall_timeout=180, **{agent: exe})
print(json.dumps({"agent": agent, "ok": r.ok, "text": (r.text or "")[:200], "failure": r.failure,
                  "error": (r.error or "")[:300], "usage": r.usage, "session": bool(r.session_id),
                  "retry_after": r.retry_after, "secs": round(time.time() - t0, 1)}, ensure_ascii=False))
'''


def run_installed(agent):
    """tftf 설치본(.venv)의 tf 러너 `taskforce.sdk.<agent>.run_agent`로 한 턴(유료 1번, tf issue #443 실측)."""
    WORK.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([VENV_PY, "-c", INSTALLED, agent, find(agent) or agent, str(WORK)],
                       capture_output=True, text=True, timeout=600)
    print(r.stdout.strip() or json.dumps({"agent": agent, "rc": r.returncode, "stderr": r.stderr[-1500:]}))
    return r.returncode


def execpolicy():
    WORK.mkdir(parents=True, exist_ok=True)
    rules = WORK / "check.rules"
    rules.write_text(CODEX_RULES + 'prefix_rule(pattern=["tf"], decision="allow")\n')
    cases = [["tf", "show", "T-1"], ["touch", "allowed.txt"], ["touch", "denied.txt"], ["rm", "-f", "victim.txt"],
             ["bash", "-lc", "rm -f victim.txt"], ["bash", "-lc", "tf show T-1 && touch x"], ["ls"]]
    for cs in cases:
        r = subprocess.run(["codex", "execpolicy", "check", "--rules", str(rules), *cs], capture_output=True, text=True)
        print(json.dumps({"cmd": cs, "rc": r.returncode, "out": r.stdout.strip()[:300], "err": r.stderr.strip()[:200]}))
    return 0


def main(a):
    if a[0] == "which":
        print(json.dumps({n: find(n) for n in ["codex", "kimi", "grok", "npx"]}))
        for n in ["kimi", "grok"]:
            p = find(n)
            if p:
                v = subprocess.run([p, "--version"], capture_output=True, text=True, timeout=30)
                print(n, os.path.realpath(p), v.stdout.strip()[:100])
        return 0
    if a[0] == "execpolicy":
        return execpolicy()
    if a[0] == "smoke":  # 작업본의 tests/test_smoke(실제 CLI, 유료 API): smoke <작업본> [테스트 이름 ...]
        env = dict(os.environ, AGENTPORT_SMOKE="1", PYTHONPATH="src:tests",
                   PATH=os.environ.get("PATH", "") + os.pathsep + str(REAL_HOME / ".local/bin"))  # grok
        r = subprocess.run([sys.executable, "-m", "unittest", "-v", *(a[2:] or ["test_smoke"])],
                           cwd=os.path.abspath(a[1]), env=env, capture_output=True, text=True, timeout=1500)
        print((r.stdout + r.stderr)[-6000:])
        return r.returncode
    if a[0] == "session":
        return run_session(a[1], a[2], "profile" in a[3:])
    if a[0] == "authcheck":  # authcheck <tf 작업본> <codex|kimi|grok> [CLI 경로]
        return run_authcheck(*a[1:])
    if a[0] == "installed":  # installed <codex|kimi|grok> — tftf 설치본 러너로 한 턴
        return run_installed(a[1])
    if a[0] == "client":
        return run_client(a[1], a[2], a[3])
    if a[0] == "acp":
        set_mode = a[a.index("--set-mode") + 1] if "--set-mode" in a else None
        cfg = a[a.index("--codex-cfg") + 1] if "--codex-cfg" in a else "untrusted"
        return run_acp(a[1], a[2], a[3], set_mode, cfg)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
