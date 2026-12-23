import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from Lab.Backend.Fleet import integration
from Lab.Backend.Telemetry import collector as t

SOL = "gpt-6.2-sol"
AT = "2026-12-21T20:00:00Z"
NOW = t.stamp(AT)


def event(kind, **payload):
    return {"type": kind, "timestamp": AT, "payload": payload}


def count(n, **extra):
    return event(
        "event_msg",
        type="token_count",
        info={
            "total_token_usage": {
                "input_tokens": n,
                "cached_input_tokens": 5,
                "output_tokens": 3,
                "reasoning_output_tokens": 2,
            }
        },
        **extra,
    )


def append(path, *events):
    with path.open("ab") as f:
        for e in events:
            f.write(json.dumps(e).encode() + b"\n")


class Telemetry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name) / "Windows yol ı"
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        self.root, self.path = self.session()

    def session(self, parent=None):
        i = str(uuid4())
        path = self.home / "2026/12/21" / f"rollout-test-{i}.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        append(
            path,
            event(
                "session_meta",
                id=i,
                source={"subagent": {"thread_spawn": {"parent_thread_id": parent}}},
                cwd="private-folder",
            ),
            event("turn_context", model=SOL, effort="medium"),
            event("event_msg", type="task_started"),
        )
        return i, path

    def read(self, **kwargs):
        t.sync(self.db, self.home, self.root, "sample", **kwargs)
        return t.summary(self.db, NOW)

    def test_live_refresh_registered_only(self):
        self.read()
        child, path = self.session(self.root)
        other, _ = self.session()
        append(path, count(30))
        self.assertEqual(t.refresh_registered(self.db, self.home), [])
        # Background refresh must not inspect unregistered sessions.
        self.assertEqual(len(t.summary(self.db, NOW)["runs"][0]["agents"]), 1)
        self.read(children=[child])
        agents = t.summary(self.db, NOW)["runs"][0]["agents"]
        self.assertEqual({a["thread"] for a in agents}, {self.root, child})
        self.assertNotIn(other, {a["thread"] for a in agents})
        before = self.db.total_changes
        t.refresh_registered(self.db, self.home)
        self.assertEqual(before, self.db.total_changes)

    def test_resume_replay_and_privacy(self):
        append(
            self.path,
            count(10),
            count(10),
            event("response_item", text="private-prompt"),
        )
        self.read()
        changes = self.db.total_changes
        for _ in range(2):
            a = self.read()["runs"][0]["agents"][0]
            self.assertEqual((a["total"], a["cached"], a["reasoning"]), (13, 5, 2))
        self.assertEqual(self.db.total_changes, changes)
        append(self.path, count(22), event("event_msg", type="task_complete"))
        a = self.read()["runs"][0]["agents"][0]
        self.assertEqual(
            (a["lane"], a["total"], a["status"]), ("conductor", 25, "done")
        )
        self.assertNotIn("private-", str(list(self.db.iterdump())))
        self.assertEqual(t.runtime(self.root, self.home), (SOL, "medium"))

    def test_partial_malformed_and_truncation(self):
        line = json.dumps(count(11)).encode()
        with self.path.open("ab") as f:
            f.write(b"invalid\nnull\n" + line[:20])
        a = self.read()["runs"][0]["agents"][0]
        self.assertIsNone(a["total"])
        self.assertEqual(a["malformed"], 1)
        with self.path.open("ab") as f:
            f.write(line[20:] + b"\n")
        self.assertEqual(self.read()["runs"][0]["agents"][0]["total"], 14)
        self.path.write_bytes(b"")
        append(self.path, event("session_meta", id=self.root), count(4))
        self.assertEqual(self.read()["runs"][0]["agents"][0]["total"], 7)

    def test_nested_and_explicit(self):
        child, _ = self.session(self.root)
        nested, _ = self.session(child)
        cli, _ = self.session()
        self.session()
        self.read(children=[cli], discover=True)
        agents = self.read()["runs"][0]["agents"]
        self.assertEqual(
            {a["thread"]: a["parent"] for a in agents},
            {self.root: None, child: self.root, nested: child, cli: self.root},
        )
        with self.assertRaises(ValueError):
            self.read(children=["../other"])

    def test_rebuild_preserves_same_turn_marks(self):
        self.read()
        self.db.execute("""UPDATE orchestra_sessions SET data=json_set(data,
                        '$.format', 1, '$.tests', 'passed', '$.decision', 'accepted')""")
        result = self.read()["runs"][0]
        self.assertEqual((result["tests"], result["decision"]), ("passed","accepted"))
        started = event("event_msg", type="task_started")
        started["timestamp"] = "2026-12-21T20:01:00Z"
        append(self.path, started)
        resumed = self.read()["runs"][0]
        self.assertIsNone(resumed["tests"])
        self.assertIsNone(resumed["decision"])

    def test_duplicate_rollout_and_fresh_context(self):
        import shutil
        other = self.path.with_name(f"rollout-resumed-{self.root}.jsonl")
        append(self.path, count(100))
        self.read()
        shutil.copyfile(self.path, other)
        started = event("event_msg", type="task_started", turn_id=str(uuid4()))
        started["timestamp"] = "2026-12-21T20:01:00Z"
        append(other, started)
        self.assertIsNone(t.runtime(self.root, self.home))
        context = event("turn_context", model=SOL, effort="high", turn_id=started["payload"]["turn_id"])
        context["timestamp"] = started["timestamp"]
        total = count(200)
        total["timestamp"] = started["timestamp"]
        append(other, context, total)
        self.assertEqual(t.runtime(self.root, self.home), (SOL, "high"))
        self.assertEqual(self.read()["runs"][0]["agents"][0]["total"], 203)
        append(self.path, count(300))
        self.assertIsNone(t.runtime(self.root, self.home))
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.read()

    def test_quota(self):
        self.assertIsNone(self.read()["quota"]["weekly"])
        append(
            self.path,
            count(
                9,
                rate_limits={
                    "limit_id": "codex",
                    "primary": {
                        "window_minutes": 300,
                        "used_percent": 15,
                        "resets_at": int(NOW + 120),
                    },
                    "secondary": {"window_minutes": 10080, "used_percent": 5},
                },
            ),
            count(10, rate_limits={"limit_id": "other", "primary": {}}),
        )
        q = self.read()["quota"]
        self.assertEqual(q["five_hour"]["remaining"], 85)
        self.assertFalse(q["weekly"]["stale"])
        self.assertTrue(t.summary(self.db, NOW + 121)["quota"]["five_hour"]["stale"])
        self.assertTrue(t.summary(self.db, NOW + 2701)["quota"]["weekly"]["stale"])
        append(self.path, count(15, rate_limits={"limit_id": "codex", "secondary": []}))
        self.assertIsNone(self.read()["quota"]["weekly"])

    def test_mixed_model_and_incomplete(self):
        append(
            self.path,
            count(5),
            event("turn_context", model="gpt-6-luna", effort="low"),
            count(8),
        )
        a = self.read()["runs"][0]["agents"][0]
        self.assertIsNone(a["model"])
        self.assertEqual(a["total"], 11)
        self.assertEqual(t.summary(self.db, NOW + 3000)["runs"][0]["status"], "unknown")

    def test_legacy_and_fleet(self):
        self.db.execute("CREATE TABLE runs(id INTEGER PRIMARY KEY,data TEXT)")
        self.db.execute(
            "INSERT INTO runs VALUES(1,?)",
            (
                json.dumps(
                    {
                        "id": 1,
                        "status": "done",
                        "task": "private",
                        "lanes": [
                            {"supplied": True},
                            {
                                "lane": "1",
                                "status": "done",
                                "model": SOL,
                                "usage": {
                                    "input_tokens": 4,
                                    "output_tokens": 1,
                                    "cached_input_tokens": 2,
                                },
                            },
                        ],
                    }
                ),
            ),
        )
        data = t.summary(self.db)
        self.assertNotIn("private", str(data))
        self.assertEqual(t.compact(data)["known_tokens"], {SOL: 5})
        self.assertEqual(len(data["runs"][0]["agents"]), 1)


class Isolation(unittest.IsolatedAsyncioTestCase):
    async def test_real_detached_diff_and_ownership(self):
        # Windows loses empty GIT_CONFIG_VALUE_N on environ restoration in other tests.
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict("os.environ", GIT_CONFIG_COUNT="0"),
        ):
            root = Path(tmp).resolve()

            def git(*args):
                result = subprocess.run(
                    ["git", *args], cwd=root, capture_output=True, check=False
                )
                self.assertEqual(result.returncode, 0, result.stderr)

            git("init", "-b", "main")
            git("config", "user.name", "Fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "commit.gpgsign", "false")
            git("config", "core.autocrlf", "false")
            (root / "server.py").write_bytes(b"pass\n")
            git("add", "server.py")
            git("commit", "-m", "base")
            with patch.object(integration, "ROOT", root):
                job = integration.Integration({"id": 1}, lambda *args: None)
                job.test = AsyncMock()
                await job.prepare(2)
                lane = job.folder / "1"
                (lane / "server.py").write_bytes(b"pass\npass\n")
                self.assertEqual((job.folder / "2/server.py").read_bytes(), b"pass\n")
                self.assertEqual((root / "server.py").read_bytes(), b"pass\n")
                a = {"lane": "1", "role": "test"}
                with self.assertRaises(RuntimeError):
                    await job.collect(a, "main.tsx")
                await job.collect(a, "server.py")
                self.assertEqual((a["files"], a["added"], a["deleted"]), (1, 1, 0))

    async def test_gate_failure(self):
        job = integration.Integration({"id": 1}, lambda *args: None)
        job._check = AsyncMock(side_effect=RuntimeError())
        with self.assertRaises(RuntimeError):
            await job.test(None, "Birleşik sürüm")
        self.assertEqual(job.run["tests"], "failed")
