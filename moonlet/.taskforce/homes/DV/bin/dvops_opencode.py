"""DV-470: OpenCode(오픈소스 코딩 에이전트 CLI) 설치·헤드리스 실측 — dvops.py `opencode …`가 부른다(UP-197 설치 승인).

  opencode install                 — npm 전역으로 opencode-ai 설치(있으면 최신으로) → 경로·버전
  opencode price <글자…>          — OpenRouter 공개 목록에서 id에 그 글자가 든 모델의 가격·컨텍스트·도구 지원(키 없음, DV-1871)
  opencode help [하위 명령]        — `opencode [하위] --help`
  opencode run <ID> <세션|-> <모델> <글…>
                                   — work/oc-<ID>/repo(없으면 만듦)에서 `opencode run --format json` 한 번. 날 JSON 줄을 찍는다.
                                     키는 설정 글의 `{file:~/srv/moonlet/secrets/openrouter.key}`로 경로만 가리킨다(내용 안 읽음).
                                     데이터·설정·캐시는 work/oc-<ID>/xdg 아래(사람의 ~/.local/share/opencode와 섞이지 않게).
"""
import json
import os
import shutil
import subprocess

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
KEY = "/Users/stella/srv/moonlet/secrets/openrouter.key"


def _bin():
    for p in ("/opt/homebrew/bin/opencode", shutil.which("opencode") or ""):
        if p and os.path.exists(p):
            return p
    return None


def install():
    p = subprocess.run(["/opt/homebrew/bin/npm", "install", "-g", "opencode-ai@latest"], capture_output=True, text=True)
    print((p.stdout + p.stderr).strip()[-3000:])
    b = _bin()
    if not b:
        print("opencode 바이너리를 못 찾음")
        return 1
    v = subprocess.run([b, "--version"], capture_output=True, text=True)
    print("bin", b, os.path.realpath(b), "version", (v.stdout + v.stderr).strip())
    return p.returncode


def help_(*sub):
    p = subprocess.run([_bin(), *sub, "--help"], capture_output=True, text=True)
    print((p.stdout + p.stderr).strip())
    return 0


def run(tid, session, model, *words):
    base = f"{HOME}/work/oc-{tid}"
    repo = f"{base}/repo"
    if not os.path.isdir(repo):
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(["git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init"], check=True)
    cfg = {
        "$schema": "https://opencode.ai/config.json",
        "autoupdate": False,
        "share": "disabled",
        "provider": {"openrouter": {"options": {"apiKey": "{file:" + KEY + "}"}}},
        "permission": {"edit": "allow", "bash": "allow", "webfetch": "allow",
                       "external_directory": {"*": "ask", f"{base}/allowed/**": "allow", "/Users/stella/srv/moonlet/secrets/**": "deny"},
                       "read": {"*": "allow", "/Users/stella/srv/moonlet/secrets/**": "deny"}},
    }
    os.makedirs(f"{base}/allowed", exist_ok=True)
    with open(f"{base}/allowed/note.txt", "w") as f:
        f.write("바깥 허용 폴더의 시험 글\n")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    env.update({
        "PWD": repo,  # opencode는 cwd가 아니라 PWD를 작업 폴더로 본다(첫 실측에서 DV 홈에 썼다)
        "OPENCODE_CONFIG_CONTENT": json.dumps(cfg),
        "XDG_DATA_HOME": f"{base}/xdg/data", "XDG_CONFIG_HOME": f"{base}/xdg/config",
        "XDG_CACHE_HOME": f"{base}/xdg/cache", "XDG_STATE_HOME": f"{base}/xdg/state",
    })
    argv = [_bin(), "run", "--format", "json", "-m", model]
    if session != "-":
        argv += ["--session", session]
    argv += ["--", " ".join(words)]
    p = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    print("exit", p.returncode)
    for line in p.stdout.splitlines():
        print("OUT", line[:1500])
    print("ERR", p.stderr.strip()[-3000:])
    return p.returncode


def price(*words):
    """공개 /models(키 없음): id에 글자가 든 모델의 100만 토큰당 입력·출력·캐시 읽기 달러, 컨텍스트, 도구 지원."""
    import urllib.request
    with urllib.request.urlopen("https://openrouter.ai/api/v1/models", timeout=30) as r:
        data = json.loads(r.read())["data"]

    def usd(m, k):
        try:
            return f"{float(m['pricing'][k]) * 1e6:.3f}"
        except (KeyError, ValueError, TypeError):
            return "-"
    for m in sorted(data, key=lambda m: m["id"]):
        if any(w in m["id"] for w in words):
            print(m["id"], "in", usd(m, "prompt"), "out", usd(m, "completion"), "cache", usd(m, "input_cache_read"), "ctx", m.get("context_length"),
                  "tools", "tools" in (m.get("supported_parameters") or []))
    return 0


def main(a):
    if a[:1] == ["price"] and len(a) >= 2:
        return price(*a[1:])
    if a == ["install"]:
        return install()
    if a[:1] == ["help"]:
        return help_(*a[1:])
    if a[:1] == ["run"] and len(a) >= 5:
        return run(*a[1:])
    print(__doc__)
    return 2
