import json
import sys
import tempfile
import unittest
from pathlib import Path

from verify import Check, lab_plan, run


def python_check(name, code, **kwargs):
    return Check(name, [sys.executable, "-c", code], **kwargs)


class VerifyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.log_root = self.root / "logs"

    def assert_results(self, result, expected):
        self.assertEqual(
            result["status"],
            "PASSED" if all(status == "PASSED" for _, status in expected) else "FAILED",
        )
        checks = result["checks"]
        self.assertEqual([(check["name"], check["status"]) for check in checks], expected)
        for check in checks:
            self.assertIsInstance(check["duration_seconds"], float)
            self.assertGreaterEqual(check["duration_seconds"], 0)
            if check["exit_code"] is not None:
                self.assertIsInstance(check["exit_code"], int)
            if check["log"] is not None:
                self.assertIsInstance(check["log"], str)
                self.assertTrue(Path(check["log"]).is_file())
        return checks

    def test_unittest_evidence(self):
        checks = [
            python_check("pass", "import unittest\nclass T(unittest.TestCase):\n def test_ok(self): pass\nunittest.main()"),
            python_check("skip", "import unittest\nclass T(unittest.TestCase):\n @unittest.skip('synthetic')\n def test_skip(self): pass\n def test_ok(self): pass\nunittest.main()"),
            python_check("zero", "import unittest; unittest.main()"),
            python_check("only-ok", "print('OK')"),
            python_check("only-count", "print('Ran 1 test in 0.001s')"),
        ]
        results = self.assert_results(run(checks, self.log_root), [
            ("pass", "PASSED"), ("skip", "SKIPPED"), ("zero", "NOT_RUN"),
            ("only-ok", "NOT_RUN"), ("only-count", "NOT_RUN"),
        ])
        self.assertEqual([check["exit_code"] for check in results],
                         [0, 0, 5 if sys.version_info >= (3, 12) else 0, 0, 0])
        self.assertEqual(results[1]["skipped"], 1)
        self.assertIn("Ran 1 test", Path(results[0]["log"]).read_text(encoding="utf-8"))

    def test_lab_keeps_both_suites_and_browser(self):
        plan = {c.name: c for c in lab_plan()}
        self.assertEqual(plan["app"].argv[1:], ["-m", "unittest", "discover"])
        self.assertEqual(plan["skill"].argv[1:], [
            "-m", "unittest", "discover", "-s", "Skills/ancalimon-orchestra/scripts"])
        self.assertEqual(plan["edge"].argv, ["node", "Tests/smoke.cjs"])
        self.assertEqual(plan["build"].argv[-2:], ["run", "build"])
        self.assertFalse(plan["skill"].needs)
        for name in ("edge", "app"):
            self.assertIn("build", plan[name].needs)

    def test_nonzero_and_missing_evidence_never_pass(self):
        result = run([
            python_check("exit5", "print('Ran 1 test in 0.01s'); print('OK'); raise SystemExit(5)"),
            python_check("silent", "pass", evidence="DONE"),
            python_check("blocked", "print('DONE')", needs=("silent",), evidence="DONE"),
        ], self.log_root)
        self.assert_results(result, [
            ("exit5", "FAILED"), ("silent", "NOT_RUN"), ("blocked", "BLOCKED"),
        ])
        self.assertEqual(result["checks"][0]["exit_code"], 5)

    def test_dependencies_and_independent_checks(self):
        forbidden = self.root / "forbidden"
        order = self.root / "order"
        forbidden_code = f"from pathlib import Path; Path({str(forbidden)!r}).touch(); print('DONE')"
        checks = [
            python_check("fail", "print('DONE'); raise SystemExit(7)", evidence="DONE"),
            python_check("dependent", forbidden_code, needs=("fail",), evidence="DONE"),
            python_check("transitive", forbidden_code, needs=("dependent",), evidence="DONE"),
            Check("missing", [str(self.root / "missing-executable")]),
            python_check("independent", f"from pathlib import Path; Path({str(order)!r}).touch(); print('DONE')", evidence="DONE"),
            python_check("after-pass", f"from pathlib import Path; assert Path({str(order)!r}).exists(); print('DONE')", needs=("independent",), evidence="DONE"),
        ]
        results = self.assert_results(run(checks, self.log_root), [
            ("fail", "FAILED"), ("dependent", "BLOCKED"), ("transitive", "BLOCKED"),
            ("missing", "BLOCKED"), ("independent", "PASSED"), ("after-pass", "PASSED"),
        ])
        self.assertEqual(results[0]["exit_code"], 7)
        self.assertEqual([check["exit_code"] for check in results[1:4]], [None] * 3)
        self.assertFalse(forbidden.exists())

    def test_timeout_does_not_stop_independent_check(self):
        checks = [
            python_check("timeout", "import time; time.sleep(10)", timeout=0.2, evidence="DONE"),
            python_check("after-timeout", "print('DONE')", evidence="DONE"),
        ]
        self.assert_results(run(checks, self.log_root), [
            ("timeout", "TIMEOUT"), ("after-timeout", "PASSED"),
        ])

    def test_literal_evidence_in_output_tail_and_small_summary(self):
        marker = "[DONE.+]"
        checks = [
            python_check("old-marker", f"print({marker!r}); print('x' * 16384)", evidence=marker),
            python_check("tail-marker", f"print('x' * 16384); print({marker!r})", evidence=marker),
            python_check("regex-lookalike", "print('D')", evidence=marker),
        ]
        result = run(checks, self.log_root)
        results = self.assert_results(result, [
            ("old-marker", "NOT_RUN"), ("tail-marker", "PASSED"),
            ("regex-lookalike", "NOT_RUN"),
        ])
        for check in results[:2]:
            self.assertGreater(Path(check["log"]).stat().st_size, 16384)
        self.assertLess(len(json.dumps(result)), 8192)

    def test_success_and_separate_log_directories(self):
        first = run([python_check("same", "print('FIRST')", evidence="FIRST")], self.log_root)
        second = run([python_check("same", "print('SECOND')", evidence="SECOND")], self.log_root)
        first_log = Path(self.assert_results(first, [("same", "PASSED")])[0]["log"])
        second_log = Path(self.assert_results(second, [("same", "PASSED")])[0]["log"])
        self.assertNotEqual(first_log.parent, second_log.parent)
        self.assertIn("FIRST", first_log.read_text(encoding="utf-8"))
        self.assertIn("SECOND", second_log.read_text(encoding="utf-8"))

    def test_invalid_plans_rejected_before_execution(self):
        side_effect = self.root / "executed"
        code = f"from pathlib import Path; Path({str(side_effect)!r}).touch(); print('DONE')"

        def valid():
            return python_check("first", code, evidence="DONE")

        invalid_plans = {
            "empty": lambda: [],
            "duplicate": lambda: [valid(), valid()],
            "forward": lambda: [valid(), python_check("second", code, needs=("third",)), python_check("third", code)],
            "missing": lambda: [valid(), python_check("second", code, needs=("absent",))],
            "self": lambda: [valid(), python_check("second", code, needs=("second",))],
            "zero-timeout": lambda: [valid(), python_check("second", code, timeout=0)],
            "negative-timeout": lambda: [valid(), python_check("second", code, timeout=-1)],
            "string-command": lambda: [valid(), Check("second", sys.executable)],
            "empty-evidence": lambda: [valid(), python_check("second", code, evidence="")],
        }
        for name, plan in invalid_plans.items():
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    run(plan(), self.log_root)
                self.assertFalse(side_effect.exists())


if __name__ == "__main__":
    unittest.main()
