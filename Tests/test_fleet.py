import asyncio
import sqlite3
import unittest
from unittest.mock import patch

# Never recover, enqueue or modify actual user runs on import.
from Lab.Backend import api
from Lab.Backend.Fleet import runtime

app = api.create_app()
s = app.state.lab


def plan(count):
    return dict(reason="test", lanes=[
        dict(task=f"scope {i}", role=f"role {i}", effort="medium")
        for i in range(count)])


class FleetTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.root = dict(id=1, start=1, events=[], lanes=[], status="running", task="review")
        s.db = sqlite3.connect(":memory:")
        api.store.initialize(s.db)
        self.addCleanup(s.db.close)
        s.runs[:] = [self.root]

    def test_count_and_scope(self):
        with patch.object(s, "MAX_LANES", 20):
            for n in (1, 2, 3, 20):
                s.validate(plan(n), False)
            for bad in (plan(0), plan(21), {}, None, dict(reason="x", lanes=[None])):
                with self.assertRaises(ValueError):
                    s.validate(bad, False)
        p = plan(2)
        p["lanes"][1]["task"] = " SCOPE  0 "
        with self.assertRaises(ValueError):
            s.validate(p, False)
        with patch.object(s, "MAX_WRITERS", 5):
            p = plan(5)
            for a, f in zip(p["lanes"], sorted(runtime.ALLOWED)):
                a["file"] = f
            s.validate(p, True)
            p["lanes"].append(p["lanes"][0])
            with self.assertRaises(ValueError):
                s.validate(p, True)

    def test_budget(self):
        with patch.dict(runtime.os.environ, FLEET_CONCURRENCY="1"):
            self.assertEqual(s.capacity(), 1)
        with patch.dict(runtime.os.environ, FLEET_CONCURRENCY="bad"):
            self.assertTrue(1 <= s.capacity() <= 6)

    async def test_parallel_and_history(self):
        active = peak = 0
        sleep = asyncio.sleep
        async def execute(a, folder=None):
            nonlocal active, peak
            if a["lane"] == "lead":
                a["plan"] = plan(5)
            else:
                active += 1
                peak = max(active, peak)
                await sleep(.01)
                active -= 1
            a["result"] = "ok"
            s.finish(a, True, "ok")
        with patch.object(s, "execute", execute), patch.object(s, "capacity", return_value=3), \
             patch.object(asyncio, "sleep", lambda delay: sleep(0)):
            await s.fleet(self.root)
        self.assertEqual(peak, 3)
        self.assertEqual(self.root["events"][-1][2], "5 rapor alındı")
        record = await s.historical_run(1)
        self.assertEqual(record["status"], "done")
        self.assertEqual(len(record["lanes"]), 6)
        self.assertEqual([e[3] for e in record["events"] if e[1]=="start"], list("12345"))
        self.assertEqual(len((await s.history())[0]["agents"]), 6)

    async def test_failure_blocks_pending(self):
        lanes = [s.new_lane(self.root, str(i), "role", "task") for i in range(1, 4)]
        async def fail(a, folder):
            s.finish(a, False, "error")
        with patch.object(s, "execute", fail), patch.object(s, "capacity", return_value=1), \
             patch.object(asyncio, "sleep"):
            await s.dispatch(lanes, None)
        self.assertTrue(all(a["status"] == "error" for a in lanes))
        self.assertEqual(sum(e[1] == "start" for e in self.root["events"]), 1)

    def test_retention(self):
        a = s.new_lane(self.root, "1", "role", "task")
        for i in range(510):
            s.emit(a, "tool", str(i))
        self.assertEqual(len(self.root["events"]), 500)
        self.assertEqual(self.root["events"][0][1], "assign")

    async def test_cancel_closes_queue(self):
        async def lead(a):
            a["plan"] = plan(3)
            s.finish(a, True, "ok")
        with patch.object(s, "execute", lead), patch.object(
                s, "dispatch", side_effect=asyncio.CancelledError):
            await s.fleet(self.root)
        self.assertEqual(self.root["status"], "error")
        self.assertEqual([a["status"] for a in self.root["lanes"][1:]], ["error"] * 3)
