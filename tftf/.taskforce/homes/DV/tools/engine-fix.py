#!/usr/bin/env python3
"""engine-fix의 기계적 단계를 한 번에(DV-289 — 고정 단계만 15턴쯤 들어 한 번 평균 48턴이었다).

  python3 tools/engine-fix.py start <issue>        스킬 1)~2) 앞: fetch · 작업본 W 준비(있으면 이어 씀) · issue 본문·코멘트 출력
  python3 tools/engine-fix.py test <issue>         스킬 3): rebase · 전체 테스트 · 통과한 커밋을 tmp/에 표시. `tf await`로 부른다(DV-316)
  python3 tools/engine-fix.py check <issue> <테스트 모듈…>   고친 테스트 파일만 W에서 포그라운드로(예: test_cli test_store)
  python3 tools/engine-fix.py impl <issue> [지시 파일]    스킬 2): engine-fix.toml impl이 codex·kimi면 그 CLI가 W에서 구현
                                                    (지시 파일이 있으면 그대로 고침) → 커밋 → test와 같은 확인. impl = claude면 11. `tf await`로(DV-531)
  python3 tools/engine-fix.py review <issue> <PR>  스킬 4.5): 구현과 이어지지 않은 새 `claude -p`가 issue·diff만 보고 검수 → PR 코멘트 · 건수. `tf await`로
  python3 tools/engine-fix.py stop <issue>        머지 없이 멈춘 issue를 검수 기록에서 끝난 것으로 표시
  python3 tools/engine-fix.py land <issue> <PR>    스킬 5)~6.7): rebase · (test가 통과시킨 커밋인지 확인) · 검수 확인 · push · squash 머지 · 정리
                                                    · venv 재설치·검증 · in-progress 떼기 · (다른 engine-fix가 없으면) base 옮기기 · 재시작 판정

<issue>는 tf 레포면 번호(`12`), agentport면 `agentport#12`(engine-fix data.repo, LEADER-1213).
agentport는 tf 엔진이 아니라서 land가 venv 재설치·검증·base 옮기기를 하지 않고 restart = "no"다.
홈에서 부른다. 판단(구현·DV 팩 홈 반영·packs 보고·done·restart)은 claude가 한다.
전체 테스트는 몇 분 걸려 실행 안에서 기다리면 실행이 끊긴다(DV-312). 그래서 test만 따로 두고 `tf await`로 맡긴다.
await 명령은 엔진 재시작 때 끊기고 처음부터 다시 돈다 — test는 다시 돌려도 같지만 land(머지)는 아니라서 land는 실행 안에서 부른다.
종료 코드: 0 끝까지 됨 · 2 rebase 충돌(W에 rebase가 걸린 채 — 고치고 `git -C W rebase --continue` 뒤 다시)
· 3 테스트 실패 · 4 push·머지 실패 · 5 venv 재설치 검증 실패(설치본 ≠ main)
· 6 land: rebase 뒤 커밋이 test가 통과시킨 것과 다름(main이 움직임 — test를 await로 다시) · 7 test: 커밋 안 한 변경이 있음
· 8 되돌림 확인 green: 코드(.py, 테스트 말고)만 base로 되돌려도 PR이 넣거나 바꾼 테스트가 다 통과함(LEADER-1327).
  test는 표시를 남기고 8, land는 PR 본문에 `no-red-test: <이유>` 줄이 없으면 머지하지 않고 8. 코드 변경이 없으면 건너뜀(skip).
· 9 land: 검수 기록이 없음, 또는 막는 단계(6번째 PR부터)인데 마지막 검수가 block · review: 검수 2회를 넘김
· 10 impl: codex·kimi를 두 번 불러도 실패(종료 코드·시간 초과)했거나 아무것도 안 바꿈 · 11 impl: 구현 모델이 claude(직접 구현)
· 12 review: 검수 실행 실패(비용 상한·시간 초과·VERDICT 줄 없음)
검수 기록(사람 지시 LEADER-1330): notes/engine-fix-review.json. 처음 검수받은 PR 5건은 trial(의견을 남기기만), 그 뒤는 enforce(block이면 land 거부).
마지막 줄은 늘 요약 JSON.
"""
import collections
import json
import os
import re
import shutil
import subprocess
import sys
import time

REPO = "vulpeszerda/taskforce-engine"
HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = os.path.join(HOME, "work", "taskforce-engine")
# 고칠 issue 하나: repo · 공유 복제본 c · 작업본 w · 브랜치 b · 이름(파일·출력용) · tf 엔진인가
Target = collections.namedtuple("Target", "n repo c w b name engine")
VENV = "/Users/stella/workspace/tftf/.venv"
# agent.toml이 claude에게 허용한 pip 한 줄과 같은 명령(DV-48)
PIP = [f"{VENV}/bin/pip", "install", "-q", "--force-reinstall", "--no-deps",
       "git+ssh://git@github.com/vulpeszerda/taskforce-engine.git@main"]
# PIP는 --no-deps라 필수 의존 agentport는 따로 깐다 — 엔진 upgrade.reinstall()과 같은 방식(tf issue #442)
AGENTPORT = [f"{VENV}/bin/pip", "install", "-q", "--upgrade",
             "agentport @ git+ssh://git@github.com/vulpeszerda/agentport.git@main"]


def agentport():
    """실패해도 재설치는 계속 — 결과 문자열만 돌려준다."""
    r = sh(*AGENTPORT, check=False)
    return "설치함" if not r.returncode else f"실패: {(r.stderr or r.stdout).strip()[-300:]}"
GH = shutil.which("gh") or "/opt/homebrew/bin/gh"
TF = shutil.which("tf") or f"{VENV}/bin/tf"
# 데몬이 메모리에 올려 둔 코드(스킬 engine-fix 7), DV-110)
DAEMON = {"core.py", "store.py", "server.py", "runner.py", "cron.py", "hooks.py",
          "manifest.py", "schema.py", "upgrade.py", "nodes.py"}


def sh(*cmd, cwd=None, check=True):
    r = subprocess.run(list(cmd), cwd=cwd, capture_output=True, text=True)
    if check and r.returncode:
        raise Step(f"{' '.join(cmd[:4])} 실패: {(r.stderr or r.stdout).strip()[-800:]}")
    return r


class Step(Exception):
    pass


def fetch(repo_dir):
    for _ in range(5):  # 다른 실행과 겹치면 cannot lock ref(공용 자원 점검표)
        r = sh("git", "-C", repo_dir, "fetch", "-q", "origin", check=False)
        if r.returncode == 0:
            return
        time.sleep(3)
    raise Step(f"fetch 실패: {r.stderr.strip()[-400:]}")


def target(arg):
    """`12` → tf 레포 issue 12, `agentport#12` → agentport issue 12. 모르는 형식이면 None."""
    m = re.fullmatch(r"(?:(agentport)#)?(\d+)", arg)
    if not m:
        return None
    n = int(m.group(2))
    if m.group(1):
        return Target(n, "vulpeszerda/agentport", os.path.join(HOME, "work", "agentport"),
                      os.path.join(HOME, "work", "wt", f"agentport-issue-{n}"), f"fix/issue-{n}", f"agentport-{n}", False)
    return Target(n, REPO, C, os.path.join(HOME, "work", "wt", f"issue-{n}"), f"fix/issue-{n}", str(n), True)


def restart_need(files):
    """PR이 바꾼 파일로 재시작 판정: yes · no · judge(cli.py·client.py — run 부분·서버 형식이 바뀌었는지 claude가 본다)."""
    top = {f.split("/", 1)[1] for f in files if f.startswith("taskforce/") and f.count("/") == 1}
    if top & DAEMON:
        return "yes"
    if top & {"cli.py", "client.py"}:
        return "judge"
    return "no"


def test_summary(out):
    """unittest 출력에서 끝 줄(Ran N · OK/FAILED)과 FAIL:/ERROR: 줄만 남긴다."""
    lines = out.splitlines()
    keep = [l for l in lines if l.startswith(("FAIL:", "ERROR:"))]
    ran = next((l for l in reversed(lines) if l.startswith("Ran ")), "")
    status = next((l for l in reversed(lines) if l.startswith(("OK", "FAILED"))), "")
    return {"ran": ran, "status": status, "failed": keep}


def run_tests(w, names=()):
    if not names and not os.path.isdir(os.path.join(w, "tests")):  # agentport 첫 issue들처럼 테스트가 아직 없는 레포
        return True, "Ran 0 tests (tests/ 없음)\n\nOK\n"
    env = dict(os.environ, PYTHONPATH=".:src:tests")  # agentport는 src/ 아래 패키지
    # await가 준 TF_AWAIT가 남으면 테스트가 부르는 tf CLI가 await 프로세스 그룹을 끝낸다(tf issue #374, DV-366)
    env.pop("TF_AWAIT", None)
    r = subprocess.run([sys.executable, "-m", "unittest", *(names or ("discover", "-s", "tests"))],
                       cwd=w, capture_output=True, text=True, env=env)
    return r.returncode == 0, r.stderr + r.stdout


def check(t, names):
    """고친 테스트 파일만 W에서 포그라운드로(DV-422 — Bash 한 줄로는 cwd·PYTHONPATH를 못 줘서). 실패면 출력 끝을 그대로."""
    ok, out = run_tests(t.w, names)
    print(out[-6000:] if not ok else json.dumps(test_summary(out), ensure_ascii=False))
    return 0 if ok else 3


def stamp(t):
    return os.path.join(HOME, "tmp", f"engine-fix-{t.name}.tested.json")


def rebase(w, s):
    """origin/main 위로 rebase — 충돌이면 None, 아니면 새 HEAD."""
    fetch(w)
    before = sh("git", "-C", w, "rev-parse", "HEAD").stdout.strip()
    if sh("git", "-C", w, "rebase", "-q", "origin/main", check=False).returncode:
        s["conflicts"] = sh("git", "-C", w, "diff", "--name-only", "--diff-filter=U").stdout.split()
        return None
    head = sh("git", "-C", w, "rev-parse", "HEAD").stdout.strip()
    s["rebased"] = head != before
    return head


def is_test(path):
    return path.startswith("tests/") or os.path.basename(path).startswith("test_")


def split_changes(name_status):
    """`git diff --name-status --no-renames` 출력 → (코드 [(상태, 경로)], 돌릴 테스트 모듈).
    코드 = 테스트가 아닌 .py(문서·팩 글·설정은 코드가 아니다). 테스트 모듈 = tests/ 아래 지우지 않은 test_*.py."""
    code, mods = [], []
    for line in name_status.splitlines():
        st, _, path = line.partition("\t")
        if not path:
            continue
        if not is_test(path):
            if path.endswith(".py"):
                code.append((st[:1], path))
        elif st[:1] != "D" and path.startswith("tests/") and os.path.basename(path).startswith("test_") \
                and path.endswith(".py"):
            mods.append(path[len("tests/"):-3].replace("/", "."))
    return code, mods


def red_check(t, base):
    """새 테스트가 수정 없이는 실패하는지(LEADER-1327): 코드 파일만 base로 되돌린 임시 작업본에서
    이번 PR이 넣거나 바꾼 테스트 모듈을 돌린다. red = 하나 이상 실패 · green = 다 통과, 또는 실패가 모듈 import·수집
    오류뿐(동작을 못 봄 — no-red-test 사유가 필요) · skip = 코드 변경 없음."""
    diff = sh("git", "-C", t.w, "diff", "--name-status", "--no-renames", base, "HEAD").stdout
    code, mods = split_changes(diff)
    if not code:
        return {"status": "skip", "why": "코드(.py) 변경 없음 — 문서·팩 글·테스트만"}
    r = {"code": [p for _, p in code], "tests": mods}
    if not mods:
        return dict(r, status="green", why="바꾼 테스트 파일 없음")
    tmp = t.w.rstrip("/") + "-red"
    sh("git", "-C", t.w, "worktree", "remove", "--force", tmp, check=False)
    sh("git", "-C", t.w, "worktree", "add", "-q", "--detach", tmp, "HEAD")
    try:
        for st, p in code:
            if st == "A":
                os.remove(os.path.join(tmp, p))
            else:
                sh("git", "-C", tmp, "checkout", base, "--", p)
        ok, out = run_tests(tmp, mods)
    finally:
        sh("git", "-C", t.w, "worktree", "remove", "--force", tmp, check=False)
    sm = test_summary(out)
    if ok:
        return dict(r, status="green", why="코드를 되돌려도 다 통과", ran=sm["ran"])
    if sm["failed"] and all(LOAD_FAIL in l for l in sm["failed"]):  # tf issue #518·DV-584 — 동작은 확인 못 함
        return dict(r, status="green", why="되돌리면 테스트 모듈 import(수집)만 실패 — 동작 red 아님",
                    ran=sm["ran"], failed=sm["failed"])
    return dict(r, status="red", ran=sm["ran"], failed=sm["failed"] or [out.strip()[-300:]])


LOAD_FAIL = "unittest.loader._FailedTest"  # 테스트 모듈을 import·수집하지 못했을 때 unittest가 내는 가짜 테스트


NO_RED = re.compile(r"^no-red-test:[ \t]*\S", re.M)


def test(t, s=None):
    w = t.w
    s = s if s is not None else {"issue": t.n, "repo": t.repo}
    try:
        if sh("git", "-C", w, "status", "--porcelain").stdout.strip():
            return done(s, 7, "커밋 안 한 변경이 있음 — 커밋한 뒤 test")
        head = rebase(w, s)
    except Step as e:
        return done(s, 4, str(e))
    if head is None:
        return done(s, 2, "rebase 충돌")
    ok, out = run_tests(w)
    s["head"], s["tests"] = head[:7], test_summary(out)
    if not ok:
        print(out[-3000:])
        return done(s, 3, "전체 테스트 실패")
    try:
        base = sh("git", "-C", w, "merge-base", "origin/main", "HEAD").stdout.strip()
        s["red"] = red_check(t, base)
    except (Step, OSError) as e:
        return done(s, 4, f"되돌림 확인 실패: {e}")
    os.makedirs(os.path.dirname(stamp(t)), exist_ok=True)
    with open(stamp(t), "w") as f:
        json.dump({"head": head, "tests": s["tests"], "red": s["red"]}, f, ensure_ascii=False)
    if s["red"]["status"] == "green":
        return done(s, 8, f"전체 테스트 통과 · 되돌림 확인 green({s['red'].get('why')}) — 테스트 보강, 또는 PR 본문에 `no-red-test: <이유>`")
    return done(s, 0, "전체 테스트 통과")


# --- 구현 모델 고르기 · 새 claude 실행의 머지 전 검수(사람 지시 LEADER-1330·1333, DV-531) ---
CONFIG = os.path.join(HOME, "engine-fix.toml")  # impl = "claude" | "codex" | "kimi"
IMPLS = ("claude", "codex", "kimi")
CODEX = shutil.which("codex") or "codex"
KIMI = shutil.which("kimi") or "kimi"
CLAUDE = shutil.which("claude") or "claude"
IMPL_TIMEOUT = 20 * 60  # codex·kimi 한 번. 두 번까지 부르니 await --timeout은 60m
REVIEW_TIMEOUT = 15 * 60
REVIEW_BUDGET = "0.50"  # 검수 한 번의 claude 비용 상한(달러) — 2회까지라 issue당 1달러 안쪽
# 검수 모델. 기본 모델·사용자 설정 그대로는 작은 diff 하나에 $1.13이 들어 상한을 넘었다(DV-531 실측)
REVIEW_MODEL = "sonnet"
TRIAL = 5  # 처음 검수받은 PR 몇 건은 의견을 남기기만 한다
MAX_ROUNDS = 2  # 검수 1회 + 다시 검수 1회
LEDGER = os.path.join(HOME, "notes", "engine-fix-review.json")
CO_AUTHOR = "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"


def impl_model():
    """engine-fix.toml의 impl. 파일이 없으면 claude. 모르는 값이면 Step."""
    if not os.path.exists(CONFIG):
        return "claude"
    import tomllib
    with open(CONFIG, "rb") as f:
        v = tomllib.load(f).get("impl", "claude")
    if v not in IMPLS:
        raise Step(f"engine-fix.toml impl = {v!r} — {'·'.join(IMPLS)} 중 하나여야 함")
    return v


def child_env():
    """밖에서 부르는 CLI에 넘길 환경 — await 표시(tf issue #374)와 바깥 claude 세션 표시를 뺀다."""
    return {k: v for k, v in os.environ.items() if k != "TF_AWAIT" and not k.startswith("CLAUDE_CODE_")
            and k != "CLAUDECODE"}


IMPL_RULES = """너는 GitHub 레포 {repo}의 issue #{n}을 고치는 개발자다. 지금 디렉터리가 그 레포의 작업본이다.
지킬 것:
- 이 디렉터리 안의 파일만 고친다. git commit·push·branch, gh, pip install, tf 명령은 부르지 않는다(커밋은 바깥 스크립트가 한다).
- 범위는 작게: issue의 판정 코멘트("tftf Leader 판정: 진행 …")가 진행시킨 범위만, 가장 단순한 방법으로. 쓰는 곳 없는 옵션·확장 지점은 넣지 않는다.
- 코드(.py)를 바꾸면 tests/ 아래 test_*.py에 테스트를 넣는다. 그 테스트는 네 수정이 없으면 실패해야 한다.
- 큰 파일(core.py·cli.py·docs/INTERFACE.md 등)은 통째로 읽지 말고 grep으로 고칠 자리를 찾는다.
- 확인은 고친 테스트 모듈만: PYTHONPATH=.:src:tests python3 -m unittest <모듈>  (전체 테스트는 바깥 스크립트가 돌린다)
- 문서·팩 글에 명령 예시를 새로 쓰면 이미 있는 같은 명령 줄과 옵션을 맞춘다.
- 끝나면 무엇을 왜 바꿨는지 한국어로 5줄 안쪽으로 요약해 답한다.
"""


def ledger():
    if os.path.exists(LEDGER):
        with open(LEDGER) as f:
            return json.load(f)
    return {"trial": TRIAL, "issues": {}}


def save_ledger(d):
    tmp = LEDGER + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, LEDGER)


def entry(d, t):
    return d["issues"].setdefault(t.name, {"repo": t.repo, "issue": t.n, "impl": [], "reviews": []})


def assign_mode(d, e):
    """처음 검수받을 때 한 번 정한다 — 앞서 trial을 받은 PR이 TRIAL건 미만이면 trial."""
    if not e.get("mode"):
        e["seq"] = sum(1 for x in d["issues"].values() if x.get("mode")) + 1  # 검수받은 PR 몇 번째
        e["mode"] = "trial" if e["seq"] <= d.get("trial", TRIAL) else "enforce"
    return e["mode"]


def report_due(d):
    """trial PR이 모두 끝났고(머지·멈춤) 아직 report를 안 냈으면 True."""
    tr = [x for x in d["issues"].values() if x.get("mode") == "trial"]
    return (not d.get("reported") and len(tr) >= d.get("trial", TRIAL)
            and all(x.get("end") for x in tr))


def issue_text(t):
    return sh(GH, "issue", "view", str(t.n), "-R", t.repo, "--comments").stdout[-30000:]


def impl_prompt(t, instr):
    issue = issue_text(t)
    p = IMPL_RULES.format(repo=t.repo, n=t.n) + "\n## issue 본문과 코멘트\n" + issue
    if instr:
        with open(instr) as f:
            p += ("\n## 이번에 할 일 — 이미 들어간 구현을 아래대로 고친다\n"
                  "(검수 의견·테스트 실패·보강 요청. 지적된 곳만 고친다)\n" + f.read())
    else:
        p += "\n## 이번에 할 일\n위 issue를 고친다.\n"
    return p


def parse_codex(out):
    """`codex exec --json` 줄들 → (마지막 agent_message, 토큰 합). DV-531 실측 모양."""
    answer, usage = "", collections.Counter()
    for line in out.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        item = m.get("item") or {}
        if m.get("type") == "item.completed" and item.get("type") == "agent_message" and item.get("text", "").strip():
            answer = item["text"].strip()
        if m.get("type") == "turn.completed":
            usage.update({k: v for k, v in (m.get("usage") or {}).items() if isinstance(v, int)})
    return answer, dict(usage)


def run_codex(t, prompt):
    """codex exec로 한 번 — 작업본 W만 쓸 수 있는 sandbox, 승인 없이. (ok, 마지막 답, 걸린 초, 이유, 토큰)."""
    t0 = time.time()
    try:
        r = subprocess.run([CODEX, "exec", "-s", "workspace-write", "-C", t.w, "--ephemeral", "--json", "-"],
                           input=prompt, capture_output=True, text=True, timeout=IMPL_TIMEOUT, env=child_env())
    except subprocess.TimeoutExpired:
        return False, "", round(time.time() - t0), f"시간 초과({IMPL_TIMEOUT // 60}분)", {}
    sec = round(time.time() - t0)
    answer, usage = parse_codex(r.stdout)
    if r.returncode:
        return False, answer, sec, f"종료 코드 {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}", usage
    return True, answer, sec, "", usage


def run_kimi(t, prompt):
    """kimi -p로 한 번(-p는 --auto와 함께 못 쓴다 — DV-531 실측). stream-json에 사용량은 없다."""
    t0 = time.time()
    try:
        r = subprocess.run([KIMI, "--output-format", "stream-json", "-p", prompt], cwd=t.w, capture_output=True,
                           text=True, timeout=IMPL_TIMEOUT, stdin=subprocess.DEVNULL, env=child_env())
    except subprocess.TimeoutExpired:
        return False, "", round(time.time() - t0), f"시간 초과({IMPL_TIMEOUT // 60}분)", {}
    sec = round(time.time() - t0)
    answer = ""
    for line in r.stdout.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if m.get("role") == "assistant" and isinstance(m.get("content"), str) and m["content"].strip():
            answer = m["content"].strip()
    if r.returncode:
        return False, answer, sec, f"종료 코드 {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}", {}
    return True, answer, sec, "", {}


RUNNERS = {"codex": lambda t, p: run_codex(t, p), "kimi": lambda t, p: run_kimi(t, p)}


def implement(t, instr=None):
    """engine-fix.toml impl이 codex·kimi면 그 CLI가 W에서 구현·고침 → 커밋 → test. 실패하면 한 번만 다시 부른다.
    impl = claude면 11(claude가 직접 구현·커밋한 뒤 test). codex·kimi가 실패해도 claude가 대신 구현하지 않는다."""
    s = {"issue": t.n, "repo": t.repo}
    if instr and not os.path.exists(instr):
        return done(s, 64, f"지시 파일 없음: {instr}")
    try:
        s["impl"] = model = impl_model()
        if model == "claude":
            return done(s, 11, "구현 모델 claude(engine-fix.toml) — 직접 구현·커밋한 뒤 test")
        if sh("git", "-C", t.w, "status", "--porcelain").stdout.strip():
            return done(s, 7, f"커밋 안 한 변경이 있음 — {model} 앞에 정리")
        before = sh("git", "-C", t.w, "rev-parse", "HEAD").stdout.strip()
        prompt = impl_prompt(t, instr)
    except Step as e:
        return done(s, 4, str(e))
    d = ledger()
    e = entry(d, t)
    tries = []
    for _ in range(2):
        ok, answer, sec, why, usage = RUNNERS[model](t, prompt)
        changed = bool(sh("git", "-C", t.w, "status", "--porcelain").stdout.strip()) or \
            sh("git", "-C", t.w, "rev-parse", "HEAD").stdout.strip() != before
        if ok and not changed:
            ok, why = False, "아무것도 안 바꿈"
        tries.append({"ok": ok, "sec": sec, "why": why, "usage": usage})
        if ok:
            break
    e["impl"].append({"model": model, "round": "fix" if instr else "impl", "tries": tries, "at": int(time.time())})
    save_ledger(d)
    s["tries"] = tries
    if not tries[-1]["ok"]:
        return done(s, 10, f"{model} 두 번 실패: {tries[-1]['why']} — claude가 대신 구현하지 않는다(needs-human)")
    os.makedirs(os.path.join(HOME, "tmp"), exist_ok=True)
    with open(os.path.join(HOME, "tmp", f"engine-fix-{t.name}.impl.md"), "w") as f:
        f.write(answer + "\n")
    s["impl_summary"] = answer[-1500:]
    try:
        if sh("git", "-C", t.w, "status", "--porcelain").stdout.strip():
            title = json.loads(sh(GH, "issue", "view", str(t.n), "-R", t.repo, "--json", "title").stdout)["title"]
            msg = (f"{'review-fix: ' if instr else ''}{title} (#{t.n})\n\n"
                   f"구현: {model} CLI(engine-fix.toml){' — 지시 파일대로 고침' if instr else ''}\n\n{CO_AUTHOR}\n")
            sh("git", "-C", t.w, "add", "-A")
            sh("git", "-C", t.w, "commit", "-q", "-m", msg)
    except Step as e:
        return done(s, 4, str(e))
    return test(t, s)


def review_point(t):
    """origin/main 위 이 브랜치의 커밋 수 — rebase해도 그대로라 '지난 검수 뒤 커밋'을 찾는 데 쓴다."""
    return int(sh("git", "-C", t.w, "rev-list", "--count", "origin/main..HEAD").stdout.strip())


REVIEW_RULES = """너는 GitHub 레포 {repo}의 PR을 머지 전에 검수한다. 이 PR은 issue #{n}을 고친다.
이 구현을 만든 대화와 너는 이어져 있지 않다. 아래 issue와 diff만 근거로 본다.
지금 디렉터리가 PR 브랜치의 작업본이다. 바뀐 함수를 부르는 다른 곳은 Grep·Read로 찾아봐도 된다(읽기만 한다).
볼 것:
- 정확성: issue가 말한 문제가 정말 풀리나. 경계 경우와 오류 경우도 본다.
- 회귀: 바뀐 함수·형식을 쓰는 다른 곳이 깨지나.
- 범위: issue의 판정 코멘트("tftf Leader 판정: 진행 …")가 진행시킨 범위 밖의 변경이 있나.
- 테스트: 새 테스트가 이 버그를 정말 잡나(수정이 없으면 실패하나).
문구·이름·스타일·취향은 적지 않는다. 근거 없는 짐작도 적지 않는다.
답 형식(한국어, 처음 보는 사람도 알게 쉬운 말로):
- 항목마다 한 줄: `- [must-fix|참고] 파일:줄 — 무엇이 틀렸나 — 왜(근거)`. 문제가 없으면 "문제 없음" 한 줄.
- 마지막 줄은 정확히 `VERDICT: block`(must-fix가 하나라도 있음) 또는 `VERDICT: pass`.
"""
VERDICT = re.compile(r"^VERDICT:\s*(pass|block)\s*$", re.M)


def review_prompt(t, e):
    """1회째: issue + 전체 diff. 2회째: issue + 지난 검수 의견 + 그 뒤 고친 부분의 diff만."""
    p = REVIEW_RULES.format(repo=t.repo, n=t.n) + "\n## issue 본문과 코멘트\n" + issue_text(t)
    if e["reviews"]:
        k = review_point(t) - e["reviews"][-1]["commits"]
        diff = sh("git", "-C", t.w, "diff", f"HEAD~{k}", "HEAD").stdout if k > 0 else "(지난 검수 뒤 커밋 없음)"
        p += ("\n## 지난 검수 의견\n" + e["reviews"][-1]["text"] +
              "\n\n## 이번 검수 — 다시 검수(고친 부분만)\n지난 must-fix가 아래 diff로 풀렸는지 항목마다 적고, "
              "고친 부분이 새로 깨뜨린 것만 본다.\n\n## 지난 검수 뒤 바뀐 diff\n")
    else:
        diff = sh("git", "-C", t.w, "diff", "origin/main...HEAD").stdout
        p += "\n## PR 전체 diff\n"
    cut = len(diff) > 60000
    return p + diff[:60000] + ("\n(diff가 길어 60000자에서 잘림 — 나머지는 작업본에서 Read)\n" if cut else "")


def run_reviewer(t, prompt):
    """구현과 이어지지 않은 새 claude 실행(세션 저장 안 함, 읽기 도구만, 비용 상한).
    (ok, 답, 비용 달러, 이유)."""
    try:
        r = subprocess.run([CLAUDE, "-p", "--output-format", "json", "--no-session-persistence", "--safe-mode",
                            "--model", REVIEW_MODEL, "--effort", "medium",
                            "--tools", "Read,Grep,Glob", "--permission-mode", "dontAsk",
                            "--max-budget-usd", REVIEW_BUDGET], cwd=t.w, input=prompt, capture_output=True,
                           text=True, timeout=REVIEW_TIMEOUT, env=child_env())
    except subprocess.TimeoutExpired:
        return False, "", 0.0, f"시간 초과({REVIEW_TIMEOUT // 60}분)"
    try:
        out = json.loads(r.stdout)
    except ValueError:
        return False, "", 0.0, f"종료 코드 {r.returncode}: {(r.stderr or r.stdout).strip()[-300:]}"
    cost = float(out.get("total_cost_usd") or 0)
    text = (out.get("result") or "").strip()
    if r.returncode or out.get("is_error") or not VERDICT.search(text):
        why = out.get("subtype") or f"종료 코드 {r.returncode}"
        return False, text, cost, f"검수 실행 실패({why}){'' if VERDICT.search(text) else ' — VERDICT 줄 없음'}"
    return True, text, cost, ""


def review(t, pr):
    """새 claude 실행으로 검수 → PR 코멘트 → 기록. 몇 분 걸려 `tf await`로 부른다."""
    s = {"issue": t.n, "repo": t.repo, "pr": pr}
    d = ledger()
    e = entry(d, t)
    if len(e["reviews"]) >= MAX_ROUNDS:
        return done(s, 9, f"검수 {MAX_ROUNDS}회를 넘김 — 안 풀렸으면 needs-human")
    try:
        prompt = review_prompt(t, e)
    except Step as ex:
        return done(s, 4, str(ex))
    ok, text, cost, why = run_reviewer(t, prompt)
    e.setdefault("review_cost", []).append(round(cost, 4))
    s["cost_usd"] = round(sum(e["review_cost"]), 4)
    if not ok:
        save_ledger(d)
        s["output"] = text[-1500:]
        return done(s, 12, f"{why} — 비용 상한이면 /Leader report, 아니면 review 다시 한 번")
    verdict = VERDICT.findall(text)[-1]
    text = VERDICT.sub("", text).strip()
    s["verdict"] = verdict
    mode = assign_mode(d, e)
    rnd = len(e["reviews"]) + 1
    e["pr"] = pr
    try:
        impl = impl_model()
    except Step:
        impl = "?"
    effect = (f"참고만 — 머지를 막지 않음(시험 {e['seq']}/{d.get('trial', TRIAL)}건째)" if mode == "trial"
              else ("머지를 막음" if verdict == "block" else "머지 가능"))
    head = (f"### claude 검수 {rnd}/{MAX_ROUNDS}{' (다시 검수 — 고친 부분만)' if rnd > 1 else ''}: "
            f"**{verdict}** · {effect}\n\n구현: {impl} · 검수: 구현과 이어지지 않은 새 claude 실행이 issue와 diff만 보고 "
            f"(사람 지시 LEADER-1330·1333). 이번 검수 비용 ${cost:.2f}.\n\n")
    body = os.path.join(HOME, "tmp", f"engine-fix-{t.name}.review{rnd}.md")
    os.makedirs(os.path.dirname(body), exist_ok=True)
    with open(body, "w") as f:
        f.write(head + text + "\n")
    try:
        sh(GH, "pr", "comment", str(pr), "-R", t.repo, "--body-file", body)
        point = review_point(t)
    except Step as ex:
        return done(s, 4, str(ex))
    e["reviews"].append({"round": rnd, "verdict": verdict, "commits": point, "at": int(time.time()),
                         "text": text[:4000]})
    save_ledger(d)
    s.update(mode=mode, round=rnd, seq=e["seq"], review=text[-2500:])
    blocks = mode == "enforce" and verdict == "block"
    nxt = ("구현 모델로 고친 뒤 review 다시" if rnd < MAX_ROUNDS else "needs-human") if blocks else "land"
    return done(s, 0, f"코멘트 올림 · 다음: {nxt}")


def finish(t, how):
    """머지·멈춤을 기록에 표시. trial이 다 끝났으면 report_due(Leader report — refs tftf.LEADER-1330)."""
    d = ledger()
    e = d["issues"].get(t.name)
    if e:
        e["end"] = how
        save_ledger(d)
    return report_due(d)


def stop(t):
    print(json.dumps({"issue": t.n, "end": "stopped", "report_due": finish(t, "stopped")}, ensure_ascii=False))
    return 0


def review_gate(t, s):
    """land 앞: 검수를 받았나, enforce에서 마지막 검수가 block이 아닌가. 막으면 이유 문자열."""
    e = ledger()["issues"].get(t.name)
    if not e or not e["reviews"]:
        return "claude 검수 기록이 없음 — review를 먼저"
    last = e["reviews"][-1]
    s["review"] = {"mode": e["mode"], "rounds": len(e["reviews"]), "last": last["verdict"]}
    if e["mode"] == "enforce" and last["verdict"] == "block":
        return "검수가 막음(block) — 구현 모델로 고치고 review 다시, 2회째도 block이면 needs-human"
    return None


def installed_commit():
    import glob
    for p in glob.glob(f"{VENV}/lib/python3*/site-packages/taskforce-*.dist-info/direct_url.json"):
        with open(p) as f:
            return json.load(f).get("vcs_info", {}).get("commit_id", "")
    return ""


def start(t):
    w, b = t.w, t.b
    if not os.path.isdir(t.c):
        sh(GH, "repo", "clone", t.repo, t.c)
    fetch(t.c)
    if os.path.isdir(w):
        state = "이어 씀"
    else:
        sh("git", "-C", t.c, "worktree", "add", "-q", "--no-track", "-b", b, w, "origin/main")
        state = "새로 만듦"
    head = sh("git", "-C", w, "rev-parse", "--short", "HEAD").stdout.strip()
    print(sh(GH, "issue", "view", str(t.n), "-R", t.repo, "--comments").stdout)
    print(json.dumps({"repo": t.repo, "worktree": w, "branch": b, "state": state, "head": head,
                      "impl": impl_model()}, ensure_ascii=False))
    return 0


def land(t, pr):
    n, w, b, C, REPO = t.n, t.w, t.b, t.c, t.repo  # 아래는 tf 레포 때와 같은 이름으로 쓴다
    s = {"issue": n, "repo": REPO, "pr": pr}
    try:
        head = rebase(w, s)
        if head is None:
            return done(s, 2, "rebase 충돌")
        tested = {}
        if os.path.exists(stamp(t)):
            with open(stamp(t)) as f:
                tested = json.load(f)
        if tested.get("head") != head:
            return done(s, 6, "이 커밋은 전체 테스트를 안 거침 — test를 tf await로 다시")
        s["tests"] = tested["tests"]
        red = tested.get("red")
        if red is None:
            return done(s, 6, "표시에 되돌림 확인이 없음(옛 test) — test를 tf await로 다시")
        s["red"] = red["status"]
        if red["status"] == "green":
            body = json.loads(sh(GH, "pr", "view", str(pr), "-R", REPO, "--json", "body").stdout)["body"] or ""
            if not NO_RED.search(body):
                return done(s, 8, "코드를 되돌려도 새 테스트가 안 실패함 — 테스트 보강, 또는 PR 본문에 `no-red-test: <이유>` 한 줄")
            s["red"] = "green(no-red-test 사유 있음)"
        why = review_gate(t, s)
        if why:
            return done(s, 9, why)
        sh("git", "-C", w, "push", "-q", "--force-with-lease", "origin", b)
        sh(GH, "pr", "merge", str(pr), "-R", REPO, "--squash", "--delete-branch", cwd=HOME)
        s["report_due"] = finish(t, "merged")
        files = sh(GH, "pr", "diff", str(pr), "-R", REPO, "--name-only").stdout.split()
        s["merge_commit"] = json.loads(sh(GH, "pr", "view", str(pr), "-R", REPO, "--json", "mergeCommit")
                                       .stdout)["mergeCommit"]["oid"][:7]
        s["restart"] = restart_need(files) if t.engine else "no"
        if t.engine:
            s["packs_DV"] = [f for f in files if f.startswith("taskforce/packs/DV/")]
    except Step as e:
        return done(s, 4, str(e))
    try:
        sh("git", "-C", C, "worktree", "remove", "--force", w)
        sh("git", "-C", C, "branch", "-D", b, check=False)
        sh("git", "-C", C, "worktree", "prune")
        os.remove(stamp(t))
        if not t.engine:  # tf 엔진이 아니다 — venv 재설치·base 옮기기·재시작 없이 라벨만 뗀다
            sh(GH, "issue", "edit", str(n), "-R", REPO, "--remove-label", "in-progress")
            fetch(C)
            s["main"] = sh("git", "-C", C, "rev-parse", "origin/main").stdout.strip()[:7]
            return done(s, 0, "끝까지 됨(tf 엔진 아님 — 재설치·base·재시작 없음)")
        sh(*PIP)
        s["agentport"] = agentport()
        fetch(C)
        main = sh("git", "-C", C, "rev-parse", "origin/main").stdout.strip()
        inst = installed_commit()
        s["main"], s["installed"] = main[:7], inst[:7]
        if inst != main:
            return done(s, 5, f"venv 재설치 실패(설치본 {inst[:7]} ≠ main {main[:7]})")
        sh(GH, "issue", "edit", str(n), "-R", REPO, "--remove-label", "in-progress")
        busy = json.loads(sh(GH, "issue", "list", "-R", REPO, "-l", "in-progress", "--state", "open",
                             "--json", "number").stdout)
        if busy:
            s["base"] = f"안 옮김(engine-fix #{', #'.join(str(i['number']) for i in busy)} 진행 중)"
        else:
            r = sh(TF, "engine-upgrade", "--reason", f"engine-fix #{n} 뒤 base 옮김", check=False)
            try:
                s["base"] = json.loads(r.stdout)
            except ValueError:
                s["base"] = {"exit": r.returncode, "out": (r.stdout + r.stderr).strip()[-800:]}
    except Step as e:
        return done(s, 5, str(e))
    return done(s, 0, "끝까지 됨")


def done(s, code, msg):
    s["result"] = msg
    print(json.dumps(s, ensure_ascii=False))
    return code


def main(argv):
    if argv == ["agentport"]:  # .venv에 agentport만 다시 깔기(land도 매번 부른다)
        s = {"agentport": agentport()}
        print(json.dumps(s, ensure_ascii=False))
        return 0 if s["agentport"] == "설치함" else 1
    t = target(argv[1]) if len(argv) >= 2 else None
    if t and len(argv) == 2 and argv[0] == "start":
        return start(t)
    if t and len(argv) == 2 and argv[0] == "test":
        return test(t)
    if t and len(argv) >= 3 and argv[0] == "check":
        return check(t, argv[2:])
    if t and len(argv) == 3 and argv[0] == "land" and argv[2].isdigit():
        return land(t, int(argv[2]))
    if t and len(argv) in (2, 3) and argv[0] == "impl":
        return implement(t, argv[2] if len(argv) == 3 else None)
    if t and len(argv) == 3 and argv[0] == "review" and argv[2].isdigit():
        return review(t, int(argv[2]))
    if t and len(argv) == 2 and argv[0] == "stop":
        return stop(t)
    print(__doc__)
    return 64


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
