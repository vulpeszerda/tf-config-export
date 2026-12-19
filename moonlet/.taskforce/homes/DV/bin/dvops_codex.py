"""DV-471: Codex(OpenAI 코딩 에이전트 CLI) 설치·헤드리스 실측 — dvops.py `codex …`가 부른다(UP-198 A 설치 승인).

  codex install                    — npm 전역으로 @openai/codex 설치(있으면 최신으로) → 경로·버전
  codex help [하위 명령…]            — `codex [하위…] --help`
  codex login-status               — `codex login status`(로그인 됐는지만. ~/.codex/auth.json 내용은 안 읽음)
  codex run <ID> <thread|-> <글…>  — work/cx-<ID>/repo(없으면 만듦)에서 `codex exec --json` 한 번(thread 주면 `exec resume`).
                                     날 JSON 줄을 찍는다. 샌드박스는 workspace-write.
  codex sandbox-test <ID>          — sandbox-exec 프로필(보호 경로 읽기 막기) 안에서 codex exec가 도는지(모델 한 턴)
"""
import os
import shutil
import subprocess

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"


def _bin():
    for p in ("/opt/homebrew/bin/codex", shutil.which("codex") or ""):
        if p and os.path.exists(p):
            return p
    return None


def install():
    p = subprocess.run(["/opt/homebrew/bin/npm", "install", "-g", "@openai/codex@latest"], capture_output=True, text=True)
    print((p.stdout + p.stderr).strip()[-3000:])
    b = _bin()
    if not b:
        print("codex 바이너리를 못 찾음")
        return 1
    v = subprocess.run([b, "--version"], capture_output=True, text=True)
    print("bin", b, os.path.realpath(b), "version", (v.stdout + v.stderr).strip())
    return p.returncode


def help_(*sub):
    p = subprocess.run([_bin(), *sub, "--help"], capture_output=True, text=True)
    print((p.stdout + p.stderr).strip())
    return 0


def login_status():
    p = subprocess.run([_bin(), "login", "status"], capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=60)
    print("exit", p.returncode, (p.stdout + p.stderr).strip()[-500:])
    return p.returncode


def _repo(tid):
    repo = f"{HOME}/work/cx-{tid}/repo"
    if not os.path.isdir(repo):
        os.makedirs(repo)
        subprocess.run(["git", "init", "-q", "-b", "main", repo], check=True)
        with open(f"{repo}/README.md", "w") as f:
            f.write(f"# {tid} 시험 레포\n")
        subprocess.run(["git", "-C", repo, "add", "."], check=True)
        subprocess.run(["git", "-C", repo, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init"], check=True)
    return repo


def _exec(argv, repo):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    p = subprocess.run(argv, cwd=repo, env=env, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=600)
    print("exit", p.returncode)
    for line in p.stdout.splitlines():
        print("OUT", line[:1500])
    print("ERR", p.stderr.strip()[-3000:])
    return p.returncode


def run(tid, thread, *words):
    repo = _repo(tid)
    argv = [_bin(), "exec"]
    if thread != "-":
        argv += ["resume", "--json", "--skip-git-repo-check", thread]
    else:
        argv += ["--json", "--skip-git-repo-check", "-s", "workspace-write", "-C", repo]
    argv.append(" ".join(words))
    return _exec(argv, repo)


def sandbox_test(tid):
    repo = _repo(tid)
    prof = ('(version 1)(allow default)'
            '(deny file-read* file-write* (subpath "/Users/stella/srv/moonlet/secrets"))')
    argv = ["/usr/bin/sandbox-exec", "-p", prof, _bin(), "exec", "--json", "--skip-git-repo-check",
            "-s", "workspace-write", "-C", repo, "README.md 첫 줄만 그대로 답해."]
    return _exec(argv, repo)


def raw(tid, sub, *args):
    """시험 레포(sub="wt"면 그 레포의 worktree work/cx-<ID>/wt)에서 `codex exec <args…>` 그대로."""
    repo = _repo(tid)
    cwd = repo
    if sub == "wt":
        cwd = f"{HOME}/work/cx-{tid}/wt"
        if not os.path.isdir(cwd):
            subprocess.run(["git", "-C", repo, "worktree", "add", "-q", "-b", "moonlet/1", cwd], check=True)
    return _exec([_bin(), "exec", *args], cwd)


def main(a):
    if a[:1] == ["raw"] and len(a) >= 4:
        return raw(*a[1:])
    if a == ["install"]:
        return install()
    if a[:1] == ["help"]:
        return help_(*a[1:])
    if a == ["login-status"]:
        return login_status()
    if a[:1] == ["run"] and len(a) >= 4:
        return run(*a[1:])
    if a[:1] == ["sandbox-test"] and len(a) == 2:
        return sandbox_test(a[1])
    print(__doc__)
    return 2
