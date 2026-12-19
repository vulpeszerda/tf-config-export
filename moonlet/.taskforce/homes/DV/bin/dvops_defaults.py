"""DV-763(LEADER-708): 그리핀 에이전트 CLI의 '기본'(모델·노력 안 줌)이 실제로 무엇으로 풀리는지 실측 — dvops.py `defaults …`가 부른다.

  defaults help <claude|codex|kimi|grok>   — 그 CLI `--help`(노력·모델 옵션 찾기)
  defaults probe <ID> <agent…>             — work/defaults-<ID>/repo에서 엔진과 같은 '기본' 인자로 한 턴씩(답은 "ok" 한 단어).
      claude: 시험 settings의 UserPromptSubmit·SessionStart·PreToolUse·Stop 훅이 받은 입력의 키·effort와 훅 env CLAUDE_EFFORT,
              init 줄(model·effort 관련 키)·result 줄 키. 이 실행의 CLAUDE_* env는 빼고 띄운다(엔진 launchd에는 없다).
      codex: thread.started 줄 + ~/.codex/sessions 기록(rollout)의 turn_context model·effort
      kimi: 출력 줄 + ~/.kimi-code/sessions 기록(wire.jsonl)에서 model·effort·thinking이 든 줄
      grok: 출력 줄 중 system/init·result(모델 칸)
  날 값만 찍는다. 토큰·키 칸은 찍지 않는다.
"""
import glob
import json
import os
import shutil
import subprocess
import sys

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
BINS = {"claude": "/opt/homebrew/bin/claude", "codex": "/opt/homebrew/bin/codex", "kimi": "/opt/homebrew/bin/kimi",
        "grok": os.path.expanduser("~/.local/bin/grok")}
SECRETISH = ("key", "token", "secret", "auth", "password")
PROMPT = "ok 한 단어만 답해. 도구는 쓰지 마."


def _env():
    return {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "MOONLET_", "ANTHROPIC"))}


def _clean(v, depth=0):
    if isinstance(v, dict):
        return {k: ("<숨김>" if any(s in k.lower() for s in SECRETISH) else _clean(x, depth + 1)) for k, x in v.items()}
    if isinstance(v, list):
        return [_clean(x, depth + 1) for x in v[:12]] + (["…"] if len(v) > 12 else [])
    if isinstance(v, str) and len(v) > 160:
        return v[:160] + "…"
    return v


def _repo(tid):
    d = f"{HOME}/work/defaults-{tid}/repo"
    if not os.path.isdir(f"{d}/.git"):
        os.makedirs(d, exist_ok=True)
        subprocess.run(["git", "init", "-q", "-b", "main", d], check=True)
        with open(f"{d}/README.md", "w") as f:
            f.write("# 기본값 실측\n")
        subprocess.run(["git", "-C", d, "add", "."], check=True)
        subprocess.run(["git", "-C", d, "-c", "user.name=dv", "-c", "user.email=dv@example.com", "commit", "-qm", "init"], check=True)
    return d


def _lines(out):
    for ln in out.splitlines():
        try:
            m = json.loads(ln)
        except ValueError:
            continue
        if isinstance(m, dict):
            yield m


def _run(argv, cwd, timeout=240):
    p = subprocess.run(argv, cwd=cwd, env=_env(), capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
    if p.returncode:
        print(f"  종료 {p.returncode} stderr: {p.stderr.strip()[-600:]}")
    return p.stdout


def probe_claude(repo, tid):
    dump = f"{HOME}/work/defaults-{tid}/hooks"
    shutil.rmtree(dump, ignore_errors=True)
    os.makedirs(dump)
    hook = f"{HOME}/work/defaults-{tid}/hook.sh"
    with open(hook, "w") as f:  # 훅 입력(stdin)과 CLAUDE_EFFORT를 파일로
        f.write(f'#!/bin/sh\nn="{dump}/$1-$(date +%s%N)"\ncat > "$n.json"\necho "${{CLAUDE_EFFORT:-}}" > "$n.env"\n')
    os.chmod(hook, 0o755)
    ev = ("UserPromptSubmit", "SessionStart", "PreToolUse", "Stop")
    settings = {"hooks": {e: [{**({"matcher": "*"} if e == "PreToolUse" else {}),
                               "hooks": [{"type": "command", "command": f"{hook} {e}"}]}] for e in ev}}
    sf = f"{HOME}/work/defaults-{tid}/settings.json"
    with open(sf, "w") as f:
        json.dump(settings, f)
    for label, extra, prompt in (("기본", [], PROMPT), ("기본+도구", [], "README.md를 Read 도구로 읽고 첫 줄만 답해."),
                                 ("--effort low", ["--effort", "low"], PROMPT)):
        print(f"── claude {label}")
        out = _run([BINS["claude"], "-p", "--output-format", "stream-json", "--verbose", "--settings", sf, *extra, prompt], repo)
        for m in _lines(out):
            if m.get("type") == "system" and m.get("subtype") == "init":
                print("  init", json.dumps({k: v for k, v in m.items() if k in ("model", "permissionMode", "apiKeySource")
                                           or "effort" in k.lower() or "think" in k.lower()}, ensure_ascii=False))
                print("  init keys", sorted(m))
            elif m.get("type") == "result":
                print("  result keys", sorted(m), "modelUsage", list((m.get("modelUsage") or {}).keys()))
                print("  result effort-ish", {k: v for k, v in m.items() if "effort" in k.lower() or "think" in k.lower()})
        for p in sorted(glob.glob(f"{dump}/*.json")):
            try:
                d = json.load(open(p))
            except ValueError:
                d = {}
            env = open(p[:-5] + ".env").read().strip()
            print(f"  hook {os.path.basename(p).split('-')[0]} keys={sorted(d)} effort={d.get('effort')!r} "
                  f"model={d.get('model')!r} env CLAUDE_EFFORT={env!r}")
            os.remove(p)
            os.remove(p[:-5] + ".env")


def probe_codex(repo, tid):
    print("── codex 기본")
    out = _run([BINS["codex"], "exec", "--json", "--skip-git-repo-check", "--ignore-user-config",
                "-c", 'sandbox_mode="danger-full-access"', "-c", 'approval_policy="never"', "--", PROMPT], repo)
    tid_ = None
    for m in _lines(out):
        print("  line", json.dumps(_clean(m), ensure_ascii=False)[:400])
        tid_ = tid_ or m.get("thread_id")
    files = glob.glob(os.path.expanduser(f"~/.codex/sessions/**/*{tid_}*.jsonl"), recursive=True) if tid_ else []
    print("  rollout", files)
    for f in files[:1]:
        for m in _lines(open(f).read()):
            t, p = m.get("type"), m.get("payload") or {}
            if t in ("turn_context", "session_meta"):
                print(f"  {t} keys", sorted(p), json.dumps(_clean(p.get("collaboration_mode") or p.get("reasoning") or {}), ensure_ascii=False)[:300])
                print(f"  {t}", json.dumps({k: v for k, v in p.items() if k in ("model", "effort", "reasoning_effort",
                      "model_provider", "summary", "cli_version", "originator") or "effort" in k}, ensure_ascii=False))


def probe_kimi(repo, tid):
    print("── kimi 기본")
    out = _run([BINS["kimi"], f"--prompt={PROMPT}", "--output-format", "stream-json"], repo)
    sid = None
    for m in _lines(out):
        print("  line", json.dumps(_clean(m), ensure_ascii=False)[:300])
        sid = sid or (m.get("session_id") if m.get("role") == "meta" else None)
    wires = glob.glob(os.path.expanduser(f"~/.kimi-code/sessions/*/{sid}/agents/main/wire.jsonl")) if sid else []
    print("  wire", wires)
    for f in wires[:1]:
        for m in _lines(open(f).read()):
            s = json.dumps(m, ensure_ascii=False)
            if any(w in s for w in ("model", "effort", "thinking")):
                print("  rec", m.get("type"), json.dumps(_clean({k: v for k, v in m.items() if k != "content"}), ensure_ascii=False)[:400])


def probe_grok(repo, tid):
    print("── grok 기본")
    out = _run([BINS["grok"], f"--single={PROMPT}", "--output-format", "streaming-messages-json", "--always-approve", "--trust"], repo)
    for m in _lines(out):
        if m.get("type") in ("system", "result") or "model" in m:
            print("  line", json.dumps(_clean({k: v for k, v in m.items() if k not in ("tools", "mcp_servers")}), ensure_ascii=False)[:600])


def main(a):
    if a[:1] == ["help"] and len(a) == 2 and a[1] in BINS:
        p = subprocess.run([BINS[a[1]], "--help"], capture_output=True, text=True, env=_env())
        print((p.stdout + p.stderr).strip())
        return 0
    if a[:1] == ["probe"] and len(a) >= 3:
        repo = _repo(a[1])
        for name in a[2:]:
            try:
                {"claude": probe_claude, "codex": probe_codex, "kimi": probe_kimi, "grok": probe_grok}[name](repo, a[1])
            except (KeyError, OSError, subprocess.TimeoutExpired) as e:
                print(f"── {name} 실패: {e!r}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
