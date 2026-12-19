"""작업본(worktree)의 테스트 파일 몇 개만 그 작업본 코드로 돌린다 — 설치본(.venv) 대신.
쓰는 법: python3 tools/wt-test.py <작업본 경로> <패턴(test_x.py)> [<패턴> …]
전체 테스트는 engine-fix.py test(tf await)로 — 이것은 고친 파일 하나 짧은 확인용."""
import os
import sys
import unittest

wt = os.path.abspath(sys.argv[1])
tests = os.path.join(wt, "tests")
sys.path[:0] = [wt, tests]
os.chdir(wt)
suite = unittest.TestSuite()
for pat in sys.argv[2:]:
    suite.addTests(unittest.defaultTestLoader.discover(tests, pattern=pat, top_level_dir=tests))
res = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if res.wasSuccessful() else 1)
