"""DV-5464: grok 모델마다 --reasoning-effort를 받는지 실측.

  python3 bin/dvops_grokeffort.py <모델> <노력>   — 빈 임시 폴더에서 grok 한 턴(도구 없음) → 종료 코드·stderr 끝·summary.json의 model·effort
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

GROK = os.path.expanduser("~/.local/bin/grok")


def main(a):
    if len(a) != 2:
        print(__doc__)
        return 2
    model, effort = a
    with tempfile.TemporaryDirectory(prefix="grokeff-") as d:
        argv = [GROK, "--single=OK 한 단어만 답해.", "--output-format", "streaming-messages-json", "--no-memory",
                "--tools", "", "--disable-web-search", "--no-subagents", "--no-plan",
                "--model", model, "--reasoning-effort", effort]
        try:
            r = subprocess.run(argv, cwd=d, capture_output=True, text=True, timeout=240, stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            print("시간 넘김")
            return 1
        sid = None
        for ln in r.stdout.splitlines():
            try:
                m = json.loads(ln)
            except ValueError:
                continue
            if isinstance(m, dict) and m.get("type") == "system" and m.get("session_id"):
                sid = m["session_id"]
        print(f"exit={r.returncode} session={sid}")
        print("stderr:", (r.stderr or "").strip()[-400:])
        if sid:
            for f in glob.glob(os.path.expanduser(f"~/.grok/sessions/*/{sid}/summary.json")):
                s = json.load(open(f))
                print("summary:", s.get("current_model_id"), s.get("reasoning_effort"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
