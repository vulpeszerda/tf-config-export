"""보기 전용 클론 view/moonlet을 origin/main에 맞추고 맞춘 커밋 앞 7자를 찍는다(UX-406).

tf는 다른 폴더의 git 쓰기 명령(fetch·checkout)을 Bash에서 막는다(tf issue #518·#521).
그래서 이 스크립트 하나만 허용 목록에 두고, 고정된 명령만 돌린다. 인자는 받지 않는다.
출력: 성공이면 마지막 줄에 7자 해시(exit 0). 실패하면 에러를 찍고 exit 1.
"""
import pathlib
import subprocess
import sys

V = pathlib.Path(__file__).resolve().parent.parent / "view" / "moonlet"


def git(*args):
    r = subprocess.run(["git", "-C", str(V), *args], capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        print(f"실패: git {' '.join(args)}\n{r.stderr.strip()}", file=sys.stderr)
        sys.exit(1)
    return r.stdout.strip()


if not (V / ".git").exists():
    print(f"실패: {V} 없음 — 홈에서 git clone https://github.com/vulpeszerda/moonlet view/moonlet", file=sys.stderr)
    sys.exit(1)
# 같은 view에서 스냅샷이 돌고 있으면 맞추지 않는다(UX-441: AW-518 도중 UX-440이 체크아웃을 바꿔 jvmTest EOFException).
r = subprocess.run(["pgrep", "-f", str(V / "scripts" / "ui-snapshot.sh")], capture_output=True, text=True)
if r.returncode == 0:
    print(f"실패: 같은 view에서 스냅샷이 돌고 있음(pid {' '.join(r.stdout.split())}) — 끝난 뒤 다시 부르거나 받아 둔 스냅샷으로 본다", file=sys.stderr)
    sys.exit(2)
git("fetch", "origin")
git("checkout", "--detach", "origin/main")
print(git("rev-parse", "--short=7", "HEAD"))
