"""engine-fix.py 확인(DV-289). git·gh는 부르지 않는 부분만 본다."""
import importlib.util
import io
import json
import os
import unittest
from unittest import mock

spec = importlib.util.spec_from_file_location(
    "ef", os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine-fix.py"))
ef = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ef)


class RestartNeed(unittest.TestCase):
    def test_daemon_code(self):
        self.assertEqual(ef.restart_need(["taskforce/core.py", "tests/test_x.py"]), "yes")

    def test_cli_needs_judgement(self):
        self.assertEqual(ef.restart_need(["taskforce/cli.py", "docs/INTERFACE.md"]), "judge")

    def test_reinstall_only(self):
        files = ["taskforce/sdk/agent_module.py", "taskforce/packs/LN/MODULE.md", "taskforce/dashboard.py", "tests/t.py"]
        self.assertEqual(ef.restart_need(files), "no")

    def test_nested_same_name_is_not_daemon(self):
        self.assertEqual(ef.restart_need(["taskforce/sdk/core.py"]), "no")


class TestSummary(unittest.TestCase):
    def test_ok(self):
        out = "....\n----------------------------------------------------------------------\nRan 500 tests in 30.1s\n\nOK (skipped=3)\n"
        self.assertEqual(ef.test_summary(out), {"ran": "Ran 500 tests in 30.1s", "status": "OK (skipped=3)", "failed": []})

    def test_failures_kept(self):
        out = "F.\nFAIL: test_a (tests.test_x.T)\nTraceback...\nERROR: test_b (tests.test_y.T)\nRan 2 tests in 0.1s\n\nFAILED (failures=1, errors=1)\n"
        s = ef.test_summary(out)
        self.assertEqual(s["failed"], ["FAIL: test_a (tests.test_x.T)", "ERROR: test_b (tests.test_y.T)"])
        self.assertEqual(s["status"], "FAILED (failures=1, errors=1)")


class Targets(unittest.TestCase):
    """agentport issue도 같은 스크립트로(LEADER-1213) — 복제본·작업본·표시 파일이 tf 레포와 겹치지 않는다."""

    def test_tf_issue_keeps_old_paths(self):
        t = ef.target("12")
        self.assertEqual((t.repo, t.c, t.engine), (ef.REPO, ef.C, True))
        self.assertTrue(t.w.endswith(os.path.join("wt", "issue-12")))

    def test_agentport(self):
        t = ef.target("agentport#12")
        self.assertEqual((t.n, t.repo, t.engine), (12, "vulpeszerda/agentport", False))
        self.assertTrue(t.c.endswith(os.path.join("work", "agentport")))
        self.assertNotEqual(t.w, ef.target("12").w)
        self.assertNotEqual(ef.stamp(t), ef.stamp(ef.target("12")))

    def test_unknown(self):
        self.assertIsNone(ef.target("other#1"))

    def test_no_tests_dir_passes(self):
        ok, out = ef.run_tests(os.path.dirname(os.path.abspath(__file__)) + "/no-such-dir")
        self.assertTrue(ok)
        self.assertIn("tests/ 없음", out)


class SplitChanges(unittest.TestCase):
    """되돌림 확인(LEADER-1327)이 무엇을 코드로, 무엇을 돌릴 테스트로 보나."""

    def test_code_and_tests(self):
        diff = ("M\ttaskforce/core.py\nA\ttaskforce/new.py\nM\ttests/test_core.py\nA\ttests/sub/test_new.py\n"
                "M\ttests/helpers.py\nD\ttests/test_old.py\nM\tdocs/INTERFACE.md\nM\ttaskforce/packs/DV/MODULE.md\n")
        code, mods = ef.split_changes(diff)
        self.assertEqual(code, [("M", "taskforce/core.py"), ("A", "taskforce/new.py")])
        self.assertEqual(mods, ["test_core", "sub.test_new"])

    def test_docs_and_packs_only_have_no_code(self):
        code, _ = ef.split_changes("M\tdocs/a.md\nM\ttaskforce/packs/LN/MODULE.md\nM\ttaskforce/packs/DV/agent.toml\n")
        self.assertEqual(code, [])

    def test_no_red_marker(self):
        self.assertTrue(ef.NO_RED.search("배경\n\nno-red-test: 리팩터라 동작이 같다\nCloses #1"))
        self.assertFalse(ef.NO_RED.search("no-red-test:\n"))
        self.assertFalse(ef.NO_RED.search("본문에 `no-red-test:` 라고만 씀"))


class RedCheck(unittest.TestCase):
    """되돌렸을 때 테스트 모듈 import만 실패하면 동작 red가 아니다(DV-584, tf issue #518 사례)."""

    def run_red(self, out):
        diff = mock.Mock(stdout="M\ttaskforce/sdk/claude.py\nM\ttests/test_tools.py\n")
        with mock.patch.object(ef, "sh", return_value=diff), \
                mock.patch.object(ef, "run_tests", return_value=(False, out)):
            return ef.red_check(mock.Mock(w="/tmp/wt/issue-1"), "base")

    IMPORT_FAIL = "ERROR: test_tools (unittest.loader._FailedTest.test_tools)\nImportError: cannot import name 'X'\n"

    def test_import_only_is_green(self):
        r = self.run_red(self.IMPORT_FAIL + "Ran 1 test in 0.0s\n\nFAILED (errors=1)\n")
        self.assertEqual(r["status"], "green")
        self.assertIn("import", r["why"])

    def test_behaviour_failure_is_red(self):
        r = self.run_red("FAIL: test_a (test_core.T.test_a)\nRan 3 tests in 0.1s\n\nFAILED (failures=1)\n")
        self.assertEqual(r["status"], "red")

    def test_import_plus_behaviour_failure_is_red(self):
        r = self.run_red(self.IMPORT_FAIL + "FAIL: test_a (test_core.T.test_a)\nRan 4 tests\n\nFAILED (failures=1, errors=1)\n")
        self.assertEqual(r["status"], "red")


class ReviewLedger(unittest.TestCase):
    """codex 구현·claude 검수(LEADER-1330·1332): 처음 5건은 trial, 6번째부터 enforce, trial이 다 끝나면 report."""

    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        p = mock.patch.object(ef, "LEDGER", os.path.join(self.dir, "ledger.json"))
        p.start()
        self.addCleanup(p.stop)

    def add(self, d, n, end=None):
        e = ef.entry(d, ef.target(str(n)))
        ef.assign_mode(d, e)
        e["reviews"].append({"verdict": "block"})
        if end:
            e["end"] = end
        return e

    def test_five_trial_then_enforce(self):
        d = ef.ledger()
        modes = [self.add(d, n)["mode"] for n in range(1, 8)]
        self.assertEqual(modes, ["trial"] * 5 + ["enforce"] * 2)
        e = d["issues"]["1"]
        ef.assign_mode(d, e)  # 다시 검수해도 바뀌지 않음
        self.assertEqual((e["mode"], e["seq"]), ("trial", 1))

    def test_report_due_after_all_trials_end(self):
        d = ef.ledger()
        for n in range(1, 5):
            self.add(d, n, end="merged")
        self.assertFalse(ef.report_due(d))
        self.add(d, 5)
        self.assertFalse(ef.report_due(d))  # 5번째가 아직 안 끝남
        d["issues"]["5"]["end"] = "stopped"
        self.assertTrue(ef.report_due(d))
        d["reported"] = True
        self.assertFalse(ef.report_due(d))

    def test_gate(self):
        d = ef.ledger()
        for n in range(1, 7):
            self.add(d, n)
        ef.save_ledger(d)
        self.assertIn("기록이 없음", ef.review_gate(ef.target("99"), {}))
        self.assertIsNone(ef.review_gate(ef.target("1"), {}))  # trial: block이어도 통과
        self.assertIn("막음", ef.review_gate(ef.target("6"), {}))  # enforce: block이면 막음
        d["issues"]["6"]["reviews"].append({"verdict": "pass"})
        ef.save_ledger(d)
        self.assertIsNone(ef.review_gate(ef.target("6"), {}))


class Codex(unittest.TestCase):
    def test_answer_and_usage_from_json(self):
        out = ('{"type":"thread.started","thread_id":"x"}\n'
               '{"type":"item.completed","item":{"type":"agent_message","text":"보겠다"}}\n'
               '{"type":"item.completed","item":{"type":"command_execution","command":"ls","exit_code":0}}\n'
               '{"type":"item.completed","item":{"type":"agent_message","text":"core.py를 고쳤다"}}\n'
               '{"type":"turn.completed","usage":{"input_tokens":100,"cached_input_tokens":40,"output_tokens":7}}\n')
        r = mock.Mock(returncode=0, stdout=out, stderr="")
        with mock.patch.object(ef.subprocess, "run", return_value=r) as run:
            ok, answer, _, why, usage = ef.run_codex(ef.target("1"), "p")
        self.assertEqual((ok, answer, why), (True, "core.py를 고쳤다", ""))
        self.assertEqual(usage, {"input_tokens": 100, "cached_input_tokens": 40, "output_tokens": 7})
        cmd = run.call_args.args[0]
        self.assertEqual(cmd[1:4], ["exec", "-s", "workspace-write"])
        self.assertEqual(run.call_args.kwargs["input"], "p")

    def test_no_change_retries_once_then_10(self):
        import subprocess as sp
        import tempfile
        w = tempfile.mkdtemp()
        sp.run(["git", "init", "-q", w], check=True)
        sp.run(["git", "-C", w, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty",
                "-m", "init"], check=True)
        t = ef.target("1")._replace(w=w)
        with mock.patch.object(ef, "LEDGER", os.path.join(w, "ledger.json")), \
                mock.patch.object(ef, "impl_model", return_value="codex"), \
                mock.patch.object(ef, "impl_prompt", return_value="p"), \
                mock.patch.object(ef, "run_codex", return_value=(True, "", 1, "", {})) as rk, \
                mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(ef.implement(t), 10)
            self.assertEqual(rk.call_count, 2)
            tries = ef.ledger()["issues"]["1"]["impl"][0]["tries"]
        self.assertEqual([x["why"] for x in tries], ["아무것도 안 바꿈"] * 2)

    def test_claude_impl_returns_11_without_calling_cli(self):
        with mock.patch.object(ef, "impl_model", return_value="claude"), \
                mock.patch.object(ef, "run_codex") as rc, mock.patch.object(ef, "run_kimi") as rk, \
                mock.patch("sys.stdout", io.StringIO()):
            self.assertEqual(ef.implement(ef.target("1")), 11)
        rc.assert_not_called()
        rk.assert_not_called()


class ImplConfig(unittest.TestCase):
    """구현 모델은 engine-fix.toml 한 곳에서(LEADER-1333). 없으면 claude."""

    def cfg(self, text):
        import tempfile
        p = os.path.join(tempfile.mkdtemp(), "engine-fix.toml")
        if text is not None:
            with open(p, "w") as f:
                f.write(text)
        return mock.patch.object(ef, "CONFIG", p)

    def test_default_claude(self):
        with self.cfg(None):
            self.assertEqual(ef.impl_model(), "claude")

    def test_pick(self):
        with self.cfg('impl = "kimi"\n'):
            self.assertEqual(ef.impl_model(), "kimi")

    def test_unknown_rejected(self):
        with self.cfg('impl = "gpt"\n'), self.assertRaises(ef.Step):
            ef.impl_model()

    def test_home_file_is_claude(self):
        self.assertEqual(ef.impl_model(), "claude")


class Reviewer(unittest.TestCase):
    """검수는 새 claude -p 실행(LEADER-1333) — 세션 저장 안 함·읽기 도구만·비용 상한."""

    def run_with(self, out, code=0):
        r = mock.Mock(returncode=code, stdout=json.dumps(out), stderr="")
        with mock.patch.object(ef.subprocess, "run", return_value=r) as run:
            res = ef.run_reviewer(ef.target("1"), "p")
        return res, run.call_args

    def test_pass_and_flags(self):
        (ok, text, cost, why), call = self.run_with(
            {"result": "- 문제 없음\nVERDICT: pass", "total_cost_usd": 0.12, "is_error": False})
        self.assertEqual((ok, cost, why), (True, 0.12, ""))
        cmd = call.args[0]
        for flag in ("-p", "--no-session-persistence", "--max-budget-usd"):
            self.assertIn(flag, cmd)
        self.assertEqual(cmd[cmd.index("--tools") + 1], "Read,Grep,Glob")
        self.assertNotIn("CLAUDECODE", call.kwargs["env"])

    def test_missing_verdict_fails(self):
        (ok, _, _, why), _ = self.run_with({"result": "괜찮아 보인다", "total_cost_usd": 0.1})
        self.assertFalse(ok)
        self.assertIn("VERDICT", why)

    def test_budget_error_fails(self):
        (ok, _, cost, why), _ = self.run_with(
            {"result": "", "is_error": True, "subtype": "error_max_budget_usd", "total_cost_usd": 0.5}, code=1)
        self.assertFalse(ok)
        self.assertIn("error_max_budget_usd", why)
        self.assertEqual(cost, 0.5)


class Usage(unittest.TestCase):
    def test_bad_args_print_usage(self):
        with mock.patch("sys.stdout", io.StringIO()) as out:
            self.assertEqual(ef.main(["land", "12"]), 64)
        self.assertIn("engine-fix.py land", out.getvalue())


if __name__ == "__main__":
    unittest.main()
