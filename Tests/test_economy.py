import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from Lab.Backend.api import create_app
from Lab.Backend.Telemetry import collector as c, economy as e


def event(kind, second=0, **payload):
    return dict(type=kind, timestamp=f"2026-01-01T00:00:{second:02}Z", payload=payload)


def usage(n, total, second=1):
    return event("event_msg", second, type="token_count", info=dict(
        last_token_usage=dict(input_tokens=n, cached_input_tokens=n//2, output_tokens=1),
        total_token_usage=dict(total_tokens=total)))


class Economy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.day = self.base / "2026/01/01"
        self.day.mkdir(parents=True)
        self.root, self.child = str(uuid4()), str(uuid4())
        self.db = sqlite3.connect(self.base / "fleet.db")
        self.addCleanup(self.db.close)

    def append(self, thread, *events):
        path = self.day / f"rollout-x-{thread}.jsonl"
        if not path.exists():
            events = (event("session_meta", id=thread), *events)
        with path.open("ab") as f:
            for entry in events:
                f.write(json.dumps(entry).encode()+b"\n")
        return path

    def sync(self, **filters):
        c.sync(self.db, self.base, self.root, "Lab")
        return e.report(self.db, self.root, **filters)

    def test_replay_resume_compaction(self):
        first = usage(10, 11)
        file = self.append(self.root, event("event_msg", type="task_started"),
                           event("turn_context", model="gpt-6", effort="high"),
                           first, first, event("compacted", 2, message="private"),
                           event("event_msg", 2, type="context_compacted"),
                           event("event_msg", 3, type="task_complete"))
        (self.day / f"rollout-copy-{self.root}.jsonl").write_bytes(file.read_bytes())
        self.assertEqual(self.sync()["stats"]["total"], 11)
        self.append(self.root, event("event_msg", 4, type="task_started"),
                    event("turn_context", 4, model="gpt-6.2-sol", effort="medium"),
                    first, usage(20, 32, 5), event("event_msg", 6, type="task_failed"))
        with patch.object(e, "consume", wraps=e.consume) as consume:
            a = self.sync()["agents"][0]
            self.assertEqual(consume.call_count, 5)
        self.assertEqual(len(a["compactions"]), 1)
        self.assertEqual(a["failed"], 21)
        self.assertEqual(a["stats"]["growth"], 2)
        self.assertEqual(a["stats"]["hit"], .5)
        self.assertEqual(a["stats"]["uncached"], 15)
        self.assertEqual(self.sync(turn=1)["stats"]["total"], 11)
        self.assertEqual(self.sync(model="gpt-6.2-sol")["stats"]["total"], 21)
        self.assertEqual(self.db.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_mirror_without_absolute_and_missing(self):
        record = event("token_usage_record", 1, response_id="private",
                       usage=dict(input_tokens=10, cached_input_tokens=5, output_tokens=1))
        self.append(self.root, record, usage(10, 11), record,
                    event("event_msg", 2, type="token_count", info=dict(
                        last_token_usage=dict(output_tokens=7), total_token_usage=dict(total_tokens=20))))
        s = self.sync()["agents"][0]["stats"]
        self.assertEqual((s["count"], s["output"]), (2, 8))
        for k in ["input", "total", "growth", "uncached", "hit"]:
            self.assertIsNone(s[k])

    def test_tool_privacy(self):
        tool = event("response_item", type="custom_tool_call", call_id="private", input="private")
        self.append(self.root, tool, tool, event("response_item", type="custom_tool_call_output",
                    call_id="private", output=[dict(text="private 7 tokens truncated")]))
        a = self.sync()["agents"][0]
        self.assertEqual(a["tools"], 1)
        self.assertEqual(a["efficiency"]["truncated"], 1)
        self.assertNotIn("private", "".join(self.db.iterdump()))
        self.assertIsNone(e.reading(dict(name="exec_command", arguments=json.dumps(
            dict(cmd="cat Lab/../Tests/test_economy.py")))))

    def test_http_registered_group(self):
        self.append(self.root, usage(10, 11))
        self.append(self.child, usage(12, 13))
        c.sync(self.db, self.base, self.root, "Lab", [self.child, self.child])
        with patch.object(c, "home", return_value=self.base), TestClient(
                create_app(self.base, host="testserver")) as client:
            url = "/telemetry/economy"
            self.assertEqual(client.get(url).status_code, 403)
            client.headers["x-fleet"] = client.get("/observer").json()["key"]
            data = client.get(url).json()
            self.assertEqual(data["stats"]["total"], 24)
            self.assertEqual(data["agents"][1]["parent"], self.root)
            self.assertEqual(client.get(url+"?agent="+self.child).json()["stats"]["total"], 13)
            self.assertEqual(client.get(url+"?root=unknown").status_code, 404)
            self.assertEqual(client.post(url).status_code, 405)

    def test_different_baselines_after_compaction(self):
        points = []
        for n in range(1, 4):
            snapshot = usage(10, 100 + n*11, n)
            record = event("token_usage_record", n, response_id=str(n),
                           usage=snapshot["payload"]["info"]["last_token_usage"],
                           thread_token_usage=dict(total_tokens=200 + n*11))
            points.extend([record, snapshot, snapshot])
        self.append(self.root, *points)
        a = self.sync()["agents"][0]
        self.assertEqual(a["stats"]["count"], 3)
        self.assertEqual(a["absolute"]["total"], 133)
        self.assertEqual(a["stats"]["total"], 33)

    def test_read_ranges_and_output_limits(self):
        self.append(self.root, event("session_meta", cwd=str(c.DB.parents[1])))
        for n in range(2):
            args = dict(cmd=f"Get-Content Tests/test_economy.py | Select-Object -Skip {n} -First 5")
            self.append(self.root, event("response_item", type="function_call",
                        name="exec_command", call_id=str(n), arguments=json.dumps(args)),
                        event("response_item", type="function_call_output", call_id=str(n),
                              output="Process exited with code 0\nOutput:\nprivate"))
        a = self.sync()["agents"][0]
        self.assertEqual(a["efficiency"]["reads"], [
            dict(path="Tests/test_economy.py", count=2, overlaps=1)])
        self.assertNotIn("private", "".join(self.db.iterdump()))

    def test_large(self):
        self.append(self.root, *(usage(10, i*11) for i in range(1, 10001)))
        self.assertEqual(self.sync()["stats"]["count"], 10000)
        with patch.object(e, "consume") as consume:
            self.assertEqual(self.sync()["stats"]["total"], 110000)
            consume.assert_not_called()
