"""issue-verdict-gate.py 확인(DV-245). gh는 가짜로 바꿔 GitHub에 쓰지 않는다."""
import importlib.util
import io
import json
import os
import subprocess
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "gate", os.path.join(os.path.dirname(os.path.abspath(__file__)), "issue-verdict-gate.py"))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def run(ticket, labels=("tftf", "accepted"), fail=False):
    calls = []

    def fake(cmd, **kw):
        calls.append(cmd[1:])
        if fail:
            raise subprocess.CalledProcessError(1, cmd, stderr="boom")
        out = {"comment": "https://example/issues/9#issuecomment-1",
               "view": json.dumps({"labels": [{"name": n} for n in labels]})}.get(cmd[2], "")
        return subprocess.CompletedProcess(cmd, 0, out, "")

    with mock.patch.object(gate.subprocess, "run", fake), \
         mock.patch("sys.stdin", io.StringIO(json.dumps(ticket))), \
         mock.patch("sys.stdout", io.StringIO()):
        return gate.main(), calls


class GateTest(unittest.TestCase):
    def test_other_action_goes_to_claude(self):
        rc, calls = run({"data": {"action": "install", "target": "AB"}})
        self.assertEqual((rc, calls), (1, []))

    def test_missing_verdict_goes_to_claude(self):
        rc, calls = run({"data": {"action": "issue_verdict", "target": "#253"}})
        self.assertEqual((rc, calls), (1, []))

    def test_accepted(self):
        rc, calls = run({"id": "DV-1", "body": "판정", "data": {"action": "issue_verdict", "target": "#9", "verdict": "accepted"}})
        self.assertEqual(rc, 0)
        self.assertEqual(calls[0][:6], ["issue", "edit", "9", "--add-label", "accepted", "--remove-label"])
        self.assertEqual(calls[1][:3], ["issue", "comment", "9"])

    def test_agentport_target(self):
        rc, calls = run({"data": {"action": "issue_verdict", "target": "agentport#2", "verdict": "accepted"}})
        self.assertEqual(rc, 0)
        self.assertEqual(calls[0][:3], ["issue", "edit", "2"])
        self.assertEqual(calls[0][-2:], ["-R", "vulpeszerda/agentport"])
        rc, calls = run({"data": {"action": "issue_verdict", "target": "#9", "verdict": "accepted"}})
        self.assertEqual(calls[0][-2:], ["-R", "vulpeszerda/taskforce-engine"])

    def test_unknown_repo_goes_to_claude(self):
        rc, calls = run({"data": {"action": "issue_verdict", "target": "other#2", "verdict": "accepted"}})
        self.assertEqual((rc, calls), (1, []))

    def test_on_hold_label_mismatch_goes_to_claude(self):
        rc, _ = run({"data": {"action": "issue_verdict", "target": "9", "verdict": "on-hold"}}, labels=("accepted",))
        self.assertEqual(rc, 1)

    def test_gh_failure_goes_to_claude(self):
        rc, _ = run({"data": {"action": "issue_verdict", "target": "#9", "verdict": "accepted"}}, fail=True)
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
