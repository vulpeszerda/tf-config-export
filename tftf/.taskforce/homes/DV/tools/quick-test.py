"""engine-fix 작업본에서 테스트 모듈 몇 개만 짧게 돌린다(전체 테스트는 engine-fix.py test로 tf await에 맡긴다).

    python3 tools/quick-test.py <issue 번호> <테스트 모듈>...   예: quick-test.py 448 test_core test_nodes

Bash 한 호출에 cd·환경 변수를 붙일 수 없어서(issue #418) cwd·PYTHONPATH를 여기서 준다. 출력은 끝 40줄만.
"""
import os
import subprocess
import sys

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(argv):
    if len(argv) < 2 or not argv[0].isdigit():
        print(__doc__)
        return 2
    w = os.path.join(HOME, "work", "wt", f"issue-{argv[0]}")
    env = dict(os.environ, PYTHONPATH=".:tests")
    p = subprocess.run([sys.executable, "-m", "unittest", "-q", *argv[1:]], cwd=w, env=env,
                       capture_output=True, text=True, timeout=600)
    out = (p.stdout + p.stderr).splitlines()
    print("\n".join(out[-40:]))
    return p.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
