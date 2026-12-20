import unittest
from unittest.mock import AsyncMock, patch
import memory


class MemoryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.run = dict(id=9, write=True, base="1"*40, status="done", merged="a"*40,
                        candidate="a"*40, lanes=[dict(lane=i, role=i, status="done")
                                               for i in ("lead", "1", "2")],
                        events=[[0, "test", "Birleşik sürüm · Geçti", "fleet"]])
        self.record = {}
        self.proofs = [{"file": "main.tsx", "revision": "b"*40},
                       {"file": "Fleet.tsx", "revision": "a"*40}]
        self.answer = dict(first="Sayaç", second="Süre", lesson="Olay zamanı",
                           verified=True, session="a"*24, thread="real-thread-fixture")

    def test_gate(self):
        self.assertTrue(memory.eligible(self.run))
        for change in (dict(write=False), dict(status="error"), dict(candidate="0"*40),
                       dict(events=[]), dict(merged=None)):
            self.assertFalse(memory.eligible({**self.run, **change}))

    async def publish(self, cli):
        with patch.object(memory, "evidence", AsyncMock(return_value=self.proofs)), \
             patch.object(memory, "review", AsyncMock(return_value=self.answer)), \
             patch.object(memory, "brain", cli):
            await memory.publish(self.run, self.record, lambda: None)

    async def test_missing_session_never_writes(self):
        self.answer["session"] = ""
        cli = AsyncMock()
        await self.publish(cli)
        cli.assert_not_awaited()
        self.assertEqual(self.record["status"], "blocked")

    async def test_wrong_session_never_writes(self):
        cli = AsyncMock(return_value={"session": "c"*24, "client": "codex"})
        await self.publish(cli)
        self.assertEqual(cli.await_count, 1)
        self.assertEqual(self.record["status"], "blocked")

    async def test_receipt_retry_reuses_note(self):
        calls = []
        async def cli(thread, action, *args, **kwargs):
            calls.append(action)
            if action == "session-writes":
                return {"session": self.answer["session"], "client": "codex"}
            source = self.record["source"]
            if action == "note-create":
                return {"status":"succeeded","source":source, "sha256":"hash",
                        "source_sync":{"status":"succeeded"}}
            if action == "note-read":
                return {"sha256":"hash","content":self.record["text"]}
            if calls.count("receipt") == 1:
                raise TimeoutError
            return {"status":"succeeded", "event_id":self.record["event"],"source":"receipts/r.md",
                    "evidence":{"status":"verified","refs":{source:"written"}}}
        await self.publish(cli)
        self.assertEqual(self.record["status"], "blocked")
        await self.publish(cli)
        self.assertEqual(self.record["status"], "saved")
        self.assertEqual(calls.count("note-create"), 1)
        self.assertEqual(calls.count("receipt"), 2)

    def test_reject_secret_and_code(self):
        for sample in ("sk-secret", "password = value", "<script>", "a"*600):
            with self.assertRaises(memory.Hold):
                memory.prose(sample)
