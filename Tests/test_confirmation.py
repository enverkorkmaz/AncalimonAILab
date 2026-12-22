import unittest
from unittest.mock import AsyncMock, patch
from Lab.Backend.Brain import memory


class ConfirmationTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.run_data = dict(id=96, mode="direct", workspace="okx", save_summary=True,
                             verified=True, thread="thread", status="done", result="sensitive raw report")

    def test_verified_only(self):
        self.assertTrue(memory.can_confirm(self.run_data))
        for change in (dict(verified=False), dict(write=True), dict(status="error"),
                       dict(save_summary=False), dict(result=""), dict(mode="fleet")):
            self.assertFalse(memory.can_confirm({**self.run_data, **change}))

    async def test_no_bridge_no_write(self):
        cli = AsyncMock(return_value={})
        record = dict(confirmed="Kaynağı inceledim.")
        with patch.object(memory, "brain", cli):
            await memory.publish(self.run_data, record, lambda: None)
        self.assertEqual(record["status"], "blocked")
        self.assertEqual(cli.await_count, 1)

    async def test_confirmed_summary_only(self):
        record = dict(confirmed="Dosya incelemesi doğrulandı.")
        async def cli(thread, action, *args, **kwargs):
            if action == "session-writes":
                return dict(client="codex", session="a"*24)
            source = record["source"]
            if action == "note-create":
                self.assertNotIn(self.run_data["result"], kwargs["data"]["text"])
                return dict(status="succeeded", source=source, sha256="abc",
                            source_sync=dict(status="succeeded"))
            if action == "note-read":
                return dict(sha256="abc", content=record["text"])
            return dict(status="succeeded", event_id=record["event"], source="receipt",
                        evidence=dict(status="verified", refs={source:"written"}))
        with patch.object(memory, "brain", cli):
            await memory.publish(self.run_data, record, lambda: None)
        self.assertEqual(record["status"], "saved")
        self.assertIn(record["confirmed"], record["text"])
