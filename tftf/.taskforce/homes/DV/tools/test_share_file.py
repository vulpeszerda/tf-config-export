"""share-file 래퍼 실동작 확인(DV-59). ingress가 떠 있어야 한다. 공유한 확인용 파일은 바로 내린다."""
import os
import re
import subprocess
import tempfile
import unittest

SF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "share-file")
ENV = {"PATH": "/usr/bin:/bin", "HOME": os.path.expanduser("~")}  # 모듈 실행처럼 PATH가 좁아도 돼야 한다


def run(*args):
    return subprocess.run([SF, *args], capture_output=True, text=True, env=ENV, timeout=300)


class ShareFileTest(unittest.TestCase):
    def test_list(self):
        r = run("list")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_share_unshare(self):
        d = os.path.expanduser("~/workspace/tftf/.taskforce/homes/DV/work")
        with tempfile.NamedTemporaryFile("w", suffix=".txt", dir=d, delete=False) as f:
            f.write("share-file 연결 확인 DV-59\n")
        try:
            r = run(f.name)
            self.assertEqual(r.returncode, 0, r.stderr)
            m = re.search(r"/files/([0-9a-f]{64})", r.stdout)
            self.assertIsNotNone(m, r.stdout)
            print("\nshared:", m.group(0))
            u = run("unshare", m.group(1))
            self.assertEqual(u.returncode, 0, u.stderr)
        finally:
            os.unlink(f.name)

    def test_missing_file(self):
        self.assertEqual(run("/nonexistent/x.html").returncode, 1)


if __name__ == "__main__":
    unittest.main()
