import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from Lab.Backend.api import create_app
from Lab.Backend.Storage import store
from Lab.Backend.Telemetry import collector as t


def fixture(total):
    db = sqlite3.connect(":memory:")
    store.initialize(db)
    root, child = str(uuid4()), str(uuid4())
    db.execute("create table orchestra_sessions(id text primary key, root text, data text)")
    for thread, parent in [(root, None), (child, root)]:
        data = dict(project="Orchestra", parent=parent, role="Explorer",
                    usage={"total": total if parent else 10}, measured=1, status="done")
        db.execute("insert into orchestra_sessions values(?,?,?)", (thread, root, json.dumps(data)))
    for i in range(1, 103):
        row = dict(id=i, start=i, status="done", task="private", lanes=[])
        if i == 2:
            row.update(thread=child, usage={"total_tokens": 1500})
            del row["lanes"]
        store.save_run(db, row, None)
    return db, root, child


class Observation(unittest.TestCase):
    def test_consistent_counts(self):
        for raw, expected, kind in [(1200, 1200, "absolute"), (None, 1500, "turn")]:
            db, root, child = fixture(raw)
            self.addCleanup(db.close)
            for focus in [None, "2", root]:
                data = t.summary(db, focus=focus)
                matches = [a for r in data["runs"] for a in r["agents"] if a["thread"] == child]
                self.assertEqual(len(matches), 1)
                a = matches[0]
                self.assertEqual((a["total"], a["usage_kind"], a["parent"]), (expected, kind, root))
                self.assertEqual(a["reported"]["role"], "Explorer")
                self.assertFalse(any(r["orchestra_evidence"] for r in data["runs"]))
            self.assertEqual(t.summary(db, focus="1", page=1)["total"], 1)
            self.assertEqual(t.summary(db, page=2)["total"], 103)
            self.assertEqual(len(t.summary(db, page=2)["runs"]), 3)

    def test_newer_lower_absolute_and_partial(self):
        state = {}
        for i, info in enumerate([{"total_token_usage": {"total_tokens": 800}},
                                  {"total_token_usage": {"total_tokens": 600}},
                                  {"last_token_usage": {"total_tokens": 50}},
                                  {"total_token_usage": {"input_tokens": 10}}]):
            t.observe(state, dict(type="event_msg", timestamp=f"2026-01-01T00:00:0{i}Z",
                                  payload=dict(type="token_count", info=info)))
        self.assertEqual(state["usage"]["total"], 600)

    def test_observer(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "kök ı"
            db = store.connect(state)
            store.save_run(db, dict(id=1, task="private-history", start=1, status="running",
                                    events=[[1,"start","sensitive","lane"]]), None)
            store.save_publication(db, dict(id=1, status="queued", text="private-note"))
            db.close()
            app = create_app(state, "testserver")
            with patch("subprocess.Popen", side_effect=AssertionError), TestClient(app) as c:
                self.assertEqual(c.get("/history").status_code, 403)
                self.assertEqual(c.get("/observer", headers={"origin":"https://other"}).status_code, 403)
                c.headers["x-fleet"] = c.get("/observer").json()["key"]
                for url in ["/runs", "/runs/1/agents/x/stop", "/runs/1/agents/x/resume", "/memory/1"]:
                    self.assertEqual(c.post(url).status_code, 405)
                self.assertEqual(c.get("/launcher").status_code, 404)
                self.assertEqual(c.get("/history").json()[0]["status"], "running")
                self.assertNotIn("private-history", c.get("/history").text)
                self.assertNotIn("private-note", c.get("/memory").text)
                self.assertNotIn("sensitive", c.get("/history/1").text)
                self.assertEqual(c.get("/memory").json()[0]["status"], "queued")
                self.assertEqual(c.get("/telemetry?focus=1&page=1").json()["total"], 1)
                self.assertEqual(c.get("/telemetry?page=0").status_code, 422)
                self.assertEqual(c.get("/skills?name=../Brain").status_code, 404)
                self.assertIn("ancalimon-orchestra", c.get("/skills").json()["body"])
            with sqlite3.connect(state / "fleet.db") as db:
                self.assertEqual(db.execute("pragma integrity_check").fetchone(), ("ok",))
            db.close()
