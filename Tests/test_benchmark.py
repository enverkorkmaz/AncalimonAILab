import copy
import json
import subprocess
import sys
import unittest

from Lab.Backend.Telemetry.benchmark import benchmark


def trial(arm, suffix="1", verdict="accepted"):
    name = arm + suffix
    model = "gpt-6.3-astra" if arm in "AC" else "gpt-6.2-sol"
    mode = "direct" if arm in "AB" else "orchestra"
    agent = dict(thread=name, lane="single" if mode == "direct" else "conductor",
                 model=model, effort="medium", model_evidence="observed",
                 input=80, cached=20, output=20, reasoning=5, total=100)
    return dict(id=name, arm=arm, task="same task", commit="abc123",
                criteria=["tests pass"], conditions={"environment": "offline"},
                model=model, effort="medium", runs=[dict(id=name, mode=mode, agents=[agent])],
                wall_seconds=12, verdict=verdict, tests="passed",
                unnecessary_delegations=0, retry_costs={"tokens": 0, "wall_seconds": 0},
                quota_delta={"reliable": True, "isolated": True, "weekly": 0.1})


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        self.trials = [trial(arm) for arm in "ABCD"]

    def test_aggregation_includes_failed_and_worker_costs(self):
        self.trials.append(trial("A", "2", "rejected"))
        conductor = self.trials[2]["runs"][0]["agents"][0]
        worker = dict(conductor, thread="worker", model="gpt-6-luna", effort="high", lane="child", parent=conductor["thread"])
        self.trials[2]["runs"][0]["agents"].append(worker)
        self.trials[4]["retry_costs"] = {"tokens": 30, "wall_seconds": 3}
        result = benchmark(self.trials)
        self.assertEqual(result["A"]["success_rate"], 0.5)
        self.assertEqual(result["A"]["tokens_per_accepted"], 200)
        self.assertEqual(result["A"]["retry_tokens"], 30)
        self.assertEqual(result["C"]["tokens"], dict(input=160, cached=40,
                                                     uncached=120, output=40,
                                                     reasoning=10, total=200))
        self.assertEqual(result["C"]["roles"]["conductor"]["total"], 100)
        self.assertEqual(result["C"]["roles"]["worker"]["total"], 100)
        self.assertEqual(result["A"]["quota_delta"]["weekly"], 0.2)

    def test_unknown_propagation(self):
        a = self.trials[0]
        a["runs"][0]["agents"][0]["cached"] = None
        a["runs"][0]["agents"][0]["total"] = None
        a["verdict"] = None
        a["quota_delta"]["isolated"] = False
        del a["wall_seconds"]
        result = benchmark(self.trials)["A"]
        for field in ("cached", "uncached", "total"):
            self.assertIsNone(result["tokens"][field])
        self.assertEqual(result["tokens"]["input"], 80)
        self.assertIsNone(result["success_rate"])
        self.assertIsNone(result["tokens_per_accepted"])
        self.assertIsNone(result["wall_seconds"])
        self.assertIsNone(result["quota_delta"]["weekly"])

    def test_rejects_unmatched_metadata(self):
        for field in ("task", "commit", "criteria", "conditions", "model", "effort"):
            with self.subTest(field=field):
                records = copy.deepcopy(self.trials)
                records[2][field] = "different"
                with self.assertRaises(ValueError):
                    benchmark(records)

    def test_rejects_duplicate_ids(self):
        for field in ("trial", "run", "thread"):
            with self.subTest(field=field):
                records = copy.deepcopy(self.trials)
                duplicate = trial("A", "2")
                if field == "trial":
                    duplicate["id"] = "A1"
                elif field == "run":
                    duplicate["runs"][0]["id"] = "A1"
                else:
                    duplicate["runs"][0]["agents"][0]["thread"] = "A1"
                with self.assertRaisesRegex(ValueError, "Duplicate"):
                    benchmark(records + [duplicate])

    def test_rejects_unobserved_model_and_missing_arm(self):
        with self.assertRaises(ValueError):
            benchmark(self.trials[:-1])
        self.trials[0]["runs"][0]["agents"][0]["model_evidence"] = "requested"
        with self.assertRaises(ValueError):
            benchmark(self.trials)

    def test_cli(self):
        result = subprocess.run([sys.executable, "-B", "-m", "Lab.Backend.Telemetry.benchmark", "-"],
                                input=json.dumps(self.trials), text=True, capture_output=True,
                                check=True)
        self.assertEqual(json.loads(result.stdout), benchmark(self.trials))


if __name__ == "__main__":
    unittest.main()

