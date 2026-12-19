"""DV-1234: 에이전트 CLI 도움말(읽기 전용) — 노바가 도구 제한을 지킬 수 있는지(셸·쓰기 끄기 옵션) 보려고.

  cli-help <codex|grok|kimi|opencode|claude> [하위 명령…]   — 그 CLI의 `<하위 명령…> --help` 출력(앞 400줄)
"""
import os
import shlex
import subprocess

BINS = {
    "codex": "/opt/homebrew/bin/node /opt/homebrew/bin/codex",
    "grok": os.path.expanduser("~/.local/bin/grok"),
    "kimi": "/opt/homebrew/bin/node /opt/homebrew/bin/kimi",
    "opencode": "/opt/homebrew/bin/opencode",
    "claude": "/opt/homebrew/bin/claude",  # DV-6918: setup-token·auth 도움말(--help만, 발급 안 함)
}


def main(a):
    if not a or a[0] not in BINS:
        print(__doc__)
        return 2
    sub = [x for x in a[1:] if x.replace("-", "").isalnum()]
    # 목록 보기(`codex features list`·`grok inspect`)는 --help 없이 — 바꾸지 않는 명령만
    tail = [] if sub[-1:] in (["list"], ["inspect"], ["models"]) else ["--help"]  # models: grok 모델 목록(DV-5464)
    argv = [*shlex.split(BINS[a[0]]), *sub, *tail]
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as e:
        print(f"실행 못 함: {e}")
        return 1
    out = (r.stdout or "") + (r.stderr or "")
    print("\n".join(out.splitlines()[:400]))
    return 0
