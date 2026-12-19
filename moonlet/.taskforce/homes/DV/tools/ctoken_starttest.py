"""DV-7630: bin/tf-engine-start.sh를 가짜 토큰 파일로 시험한다(진짜 파일·엔진은 안 건드림).
경로와 exec 대상만 바꾼 사본을 work/ctoken-test/에 만들어 돌리고, 넣은 값·state 줄을 찍는다."""
import os
import subprocess

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T = f"{DV}/work/ctoken-test"
src = open(f"{DV}/bin/tf-engine-start.sh").read()
src = src.replace('F="$HOME/.secrets/claude-code-oauth-token"', f'F="{T}/tok"')
src = src.replace('S="/Users/stella/workspace/moonlet/.taskforce/homes/DV/state/claude-token.txt"', f'S="{T}/state/claude-token.txt"')
src = src.replace('exec /Users/stella/workspace/moonlet/.venv/bin/taskforce "$@"', 'exec /usr/bin/printenv CLAUDE_CODE_OAUTH_TOKEN')
open(f"{T}/start.sh", "w").write(src)
env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CODE_OAUTH_TOKEN"}
for case, content in (("있음", None), ("빈 파일", " \n"), ("없음", "DELETE")):
    if content == "DELETE":
        os.remove(f"{T}/tok")
    elif content is not None:
        open(f"{T}/tok", "w").write(content)
    p = subprocess.run(["/bin/sh", f"{T}/start.sh", "run", "."], env=env, capture_output=True, text=True)
    print(case, "rc", p.returncode, "값", repr(p.stdout.strip()), "state", open(f"{T}/state/claude-token.txt").read().strip())
