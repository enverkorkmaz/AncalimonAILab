import unittest
from unittest.mock import AsyncMock, patch
from Lab.Backend.Brain import memory


class MemoryTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.run = dict(id=9, write=True, base="1"*40, status="done", merged="a"*40,
                        candidate="a"*40, lanes=[dict(lane=i, role=i, status="done")
                                               for i in ("lead", "1", "2")],
                        events=[[0, "test", "Birleşik sürüm · Geçti", "fleet"]])
        self.record = {}
        self.proofs = [{"file": "main.tsx", "revision": "b"*40},
                       {"file": "Fleet.tsx", "revision": "a"*40}]
        for a, proof in zip(self.run["lanes"][1:], self.proofs):
            a.update(file=proof["file"], task="Görev " + a["lane"])
        self.answer = dict(changes=[dict(file=p["file"], summary="Sayaç") for p in self.proofs],
                           lesson="Olay zamanı",
                           verified=True, session="a"*24, thread="real-thread-fixture")

    def test_gate(self):
        self.assertTrue(memory.eligible(self.run))
        for change in (dict(write=False), dict(status="error"), dict(candidate="0"*40),
                       dict(events=[]), dict(merged=None)):
            self.assertFalse(memory.eligible({**self.run, **change}))

    def test_plan_and_legacy(self):
        lead, first, second = self.run["lanes"]
        lead["plan"] = {k + a["lane"]: a[k] for a in (first, second)
                        for k in ("file", "role", "task")}
        self.assertTrue(memory.eligible(self.run))
        lead["plan"] = {"lanes": [first.copy(), second.copy()]}
        self.assertTrue(memory.eligible(self.run))
        second["task"] = "Değişik"
        self.assertFalse(memory.eligible(self.run))
        self.run["lanes"].pop()
        self.assertFalse(memory.eligible(self.run))
        del lead["plan"]
        self.assertTrue(memory.eligible(self.run))
        self.run["lanes"].pop()
        self.assertFalse(memory.eligible(self.run))

    def test_duplicate_and_gap(self):
        lead, a, b = self.run["lanes"]
        for replacement in (dict(lane="3"), dict(lane="1"), dict(file=a["file"]),
                            dict(file=".env"), dict(status="error")):
            self.assertFalse(memory.eligible({**self.run, "lanes": [lead, a, {**b, **replacement}]}))

    async def test_dynamic_evidence(self):
        for n in (1, 3, len(memory.ALLOWED)):
            children = []
            commits = []
            parent = self.run["base"]
            replies = []
            for i, path in enumerate(sorted(memory.ALLOWED)[:n], 1):
                rev = format(i + 1, "040x")
                children.append(dict(lane=str(i), role="Rol", task="Görev", file=path,
                                     status="done", commit=rev))
                commits.append(rev)
                self.run["events"].append([0, "patch", f"Rol · {path} · {rev[:9]}\nfark", "fleet"])
                replies.extend([parent, path, "fark", "kaynak"])
                parent = rev
            self.run.update(merged=parent, candidate=parent, lanes=[self.run["lanes"][0], *children])
            with patch.object(memory, "git", AsyncMock(side_effect=["", "\n".join(commits), *replies])):
                proofs = await memory.evidence(self.run)
            verdict = dict(changes=[dict(file=p["file"], summary="Özet") for p in proofs],
                           lesson="Sonuç")
            rows, text = memory.draft(self.run, proofs, verdict)
            self.assertEqual(len(rows), n + 1)
            self.assertIn(commits[-1], text)
            verdict["changes"][-1]["file"] = ".env"
            with self.assertRaises(memory.Hold):
                memory.draft(self.run, proofs, verdict)
            verdict["changes"].pop()
            with self.assertRaises(memory.Hold):
                memory.draft(self.run, proofs, verdict)
            with patch.object(memory, "git", AsyncMock(side_effect=["", "\n".join(commits[:-1])])):
                with self.assertRaises(memory.Hold):
                    await memory.evidence(self.run)
            with patch.object(memory, "git", AsyncMock(side_effect=["", "\n".join(commits), "wrong"])):
                with self.assertRaises(memory.Hold):
                    await memory.evidence(self.run)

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
