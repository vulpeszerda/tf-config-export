"""builds/EW의 고르기(eligible)·판정 묻기(awaiting_verdict) 규칙 시험(DV-419 — accepted만 넘기고, tftf 아닌 issue는 묻는다)."""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "builds", "EW"))
import ew  # noqa: E402

CASES = [  # 라벨, 넘김, 물음
    (set(), False, True),  # 라벨 없음 = 출처 모름
    ({"enhancement"}, False, True),
    ({"instance:biz-tf"}, False, True),
    ({"tftf"}, False, False),  # DV가 올릴 때 이미 묻는다
    ({"tftf", "instance:tftf"}, False, False),
    ({"accepted"}, True, False),
    ({"tftf", "accepted"}, True, False),
    ({"accepted", "needs-human"}, False, False),
    ({"accepted", "in-progress"}, False, False),
    ({"on-hold"}, False, False),
    ({"in-progress"}, False, False),  # 이미 넘어간 issue는 건드리지 않는다
]


class Select(unittest.TestCase):
    def test_cases(self):
        for names, el, aw in CASES:
            with self.subTest(names=sorted(names)):
                self.assertEqual(ew.eligible(names), el)
                self.assertEqual(ew.awaiting_verdict(names), aw)

    def test_ask_body_names_origin(self):
        sent, saved = [], []

        class C:
            def call(self, op, **kw):
                sent.append(kw)
                return {"id": "T-1"}

        ew.load_state, ew.save_state = (lambda: {}), saved.append
        for labels, want in (([], "라벨 없음(출처 모름)"), ([{"name": "instance:biz-tf"}], "`instance:biz-tf`")):
            ew.ask_verdict(C(), {"repo": ew.REPOS[0], "number": 7, "url": "u", "title": "t", "labels": labels})
            self.assertIn(want, sent[-1]["body"])
            self.assertEqual(sent[-1]["to"], "/Leader")
        self.assertEqual(saved[-1][ew.ASKED], {"7": "T-1"})
        ew.ask_verdict(C(), {"repo": "vulpeszerda/agentport", "number": 7, "url": "u", "title": "t", "labels": []})
        self.assertIn("target=`agentport#7`", sent[-1]["body"])
        self.assertEqual(saved[-1][ew.ASKED], {"agentport#7": "T-1"})


class MultiRepo(unittest.TestCase):
    """두 레포 감시(LEADER-1213): 키는 레포마다 따로, 상한은 합쳐서, data.repo를 실어 보낸다."""

    def setUp(self):
        self.state, self.sent, self.edits = {"5": "DV-1"}, [], []
        ew.load_state = lambda: json.loads(json.dumps(self.state))
        ew.save_state = lambda s: self.state.clear() or self.state.update(s)
        self.issues = []
        ew.list_issues = lambda: self.issues

        def gh(*a):
            self.edits.append(a)
            return ""
        ew.gh = gh

    def client(self):
        sent = self.sent

        class C:
            def call(self, op, **kw):
                sent.append(kw)
                return f"T-{len(sent)}"
        return C()

    def issue(self, repo, n, labels, at="2026-11-18T00:00:00Z", body=""):
        return {"repo": repo, "number": n, "title": "t", "url": "u", "createdAt": at, "body": body,
                "labels": [{"name": x} for x in labels]}

    def test_keys(self):
        self.assertEqual(ew.key(ew.REPOS[0], 5), "5")
        self.assertEqual(ew.key("vulpeszerda/agentport", 5), "agentport#5")

    def test_same_number_both_repos(self):
        ap = "vulpeszerda/agentport"
        self.issues = [self.issue(ew.REPOS[0], 1, {"accepted"}), self.issue(ap, 1, {"accepted"}, "2026-11-18T01:00:00Z")]
        out = ew.watch(self.client())
        self.assertIn("#1을", out)
        self.assertIn("agentport#1을", out)
        self.assertEqual([s["body"]["repo"] for s in self.sent], [ew.REPOS[0], ap])
        self.assertEqual(self.state["1"], "T-1")
        self.assertEqual(self.state["agentport#1"], "T-2")
        self.assertIn(("issue", "edit", "1", "-R", ap, "--add-label", "in-progress"), self.edits)

    def test_cap_counts_both_repos(self):
        ap = "vulpeszerda/agentport"
        ew.labeled_at = lambda repo, n: None
        self.issues = [self.issue(ew.REPOS[0], 9, {"in-progress"}), self.issue(ap, 2, {"in-progress"}),
                       self.issue(ap, 3, {"accepted"})]
        out = ew.watch(self.client())
        self.assertIn("상한(2)", out)
        self.assertIn("agentport#2", out)
        self.assertEqual(self.sent, [])

    def test_depends_within_repo(self):
        ap = "vulpeszerda/agentport"
        self.issues = [self.issue(ew.REPOS[0], 1, {"tftf"}),  # tf #1이 열려 있어도 agentport#2의 선행 #1과는 다르다
                       self.issue(ap, 2, {"accepted"}, body="depends-on: #1")]
        out = ew.watch(self.client())
        self.assertIn("agentport#2을", out)


if __name__ == "__main__":
    unittest.main()
