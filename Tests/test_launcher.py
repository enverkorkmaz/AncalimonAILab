import json
import sqlite3
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from pydantic import ValidationError

from Lab.Backend.Fleet import integration
from Lab.Backend import launcher

from Lab.Backend.Fleet import legacy as api
from Lab.Backend.Fleet import runtime

s = api.LegacyFleet()


SOL = runtime.MODEL
LUNA = "gpt-6-luna"
MODELS = {SOL: ["medium", "ultra"], LUNA: ["low"]}


def reply(text, thread=None):
    proc = Mock(returncode=0)
    proc.stdin.drain = AsyncMock()
    proc.wait = AsyncMock(return_value=0)
    events = [
        dict(type="thread.started", thread_id=thread or str(uuid4())),
        dict(type="item.completed", item=dict(type="agent_message", text=text)),
        dict(type="turn.completed"),
    ]
    proc.stdout.readline = AsyncMock(side_effect=[json.dumps(e).encode() for e in events] + [b""])
    return proc


def plan(**changes):
    lane = dict(role="Audit", task="Check API", model=LUNA, effort="low")
    return json.dumps(dict(reason="Separate audit", lanes=[{**lane, **changes}]))


class LauncherTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE runs (id INTEGER PRIMARY KEY, data TEXT)")
        self.enterContext(patch.multiple(s, runs=[], worker=None, db=db, active_processes={}))
        self.enterContext(patch.object(runtime.shutil, "which", return_value="codex"))
        self.enterContext(patch.object(launcher, "catalog", return_value=MODELS))
        self.cli = self.enterContext(patch.object(runtime.asyncio, "create_subprocess_exec"))
        self.runtime = self.enterContext(patch.object(runtime.telemetry, "runtime", return_value=(SOL, "medium")))

    async def launch(self, mode="direct", task="Inspect API", **kwargs):
        await s.start(api.Task(mode=mode, task=task, **kwargs))
        await s.worker
        return s.runs[0]

    def test_options(self):
        options = s.launcher_options()
        self.assertEqual(options["models"], MODELS)
        self.assertEqual(options["files"], sorted(runtime.ALLOWED))
        self.assertEqual(set(options["workspaces"]), {"lab", "okx"})
        from Lab.Backend.api import create_app
        self.assertNotIn("/launcher", [route.path for route in create_app().routes])

    async def test_invalid_fields_never_start(self):
        for fields in (
            dict(mode="unknown"), dict(workspace="../lab"), dict(merge="force"),
            dict(brain_read="yes"), dict(task="a" * 64001), dict(plan=json.loads(plan())),
            dict(auto_memory=True), dict(write=True), dict(write=True, file="../server.py"),
            dict(write=True, file="main.tsx", workspace="okx"), dict(effort="high"),
            dict(mode="fleet", write=True, file="server.py"),
        ):
            with self.subTest(fields=list(fields)), self.assertRaises((ValidationError, api.HTTPException)):
                await self.launch(**fields)
        self.assertFalse(s.runs)
        self.cli.assert_not_called()

    async def test_direct_long_task_resume_and_redaction(self):
        task = "ğ" * 63996 + "TAIL"
        proc = reply("found")
        self.cli.return_value = proc
        root = await self.launch(task=task, workspace="okx", parallel=True, criteria="verify token=redacted")
        self.assertEqual(root["status"], "done")
        self.assertTrue(root["verified"])
        self.assertFalse(root["auto_memory"])
        self.assertEqual(root["task"], task)
        self.cli.assert_awaited_once()
        prompt = proc.stdin.write.call_args.args[0].decode()
        self.assertIn(task, prompt)
        self.assertIn("verify [gizlendi]", prompt)
        self.assertIn("Do not read Brain", prompt)
        self.assertNotIn("$ancalimon-orchestra", prompt)
        self.assertIn("read-only", self.cli.call_args.args)
        self.assertNotIn(task, self.cli.call_args.args)
        self.assertEqual(self.cli.call_args.kwargs["cwd"], runtime.ROOT / "Projects/OkxWaveLab")
        self.cli.return_value = reply("again", root["thread"])
        await s.resume_agent(root["id"], "fleet")
        await s.worker
        self.assertEqual(s.runs[0]["status"], "done")
        self.assertEqual(self.cli.call_args.kwargs["cwd"], runtime.ROOT / "Projects/OkxWaveLab")

    async def test_orchestra_direct_answer(self):
        proc = reply("local answer")
        self.cli.return_value = proc
        root = await self.launch("orchestra", brain_read=True)
        prompt = proc.stdin.write.call_args.args[0].decode()
        self.assertIn("$ancalimon-orchestra", prompt)
        self.assertIn(launcher.SKILL.as_posix(), prompt)
        self.assertIn("Brain read-only", prompt)
        self.assertIn("Git commands", prompt)
        self.assertNotIn("--output-schema", self.cli.call_args.args)
        self.cli.assert_awaited_once()
        self.assertEqual(root["result"], "local answer")
        self.assertEqual(root["status"], "done")

    async def test_team_uses_dispatch_and_verifies_every_session(self):
        for observed in [(LUNA, "low"), (SOL, "medium")]:
            thread = str(uuid4())
            lead, child = reply(plan(), thread), reply("report")
            review = reply(json.dumps(dict(decision="accepted", summary="checked")),thread)
            self.cli.side_effect = [lead, child, review]
            self.runtime.side_effect = [(SOL, "medium"), observed, (SOL,"medium")]
            with patch.object(s, "dispatch", wraps=s.dispatch) as dispatch:
                root = await self.launch("orchestra", workspace="okx", criteria="cite source")
                dispatch.assert_awaited_once()
            self.assertEqual(root["status"], "done" if observed[0] == LUNA else "error")
            self.assertTrue(root["lanes"][0]["verified"])
            self.assertEqual(root["lanes"][1]["verified"], observed[0] == LUNA)
            if observed[0]==LUNA:
                self.assertEqual(root["decision"],"accepted")
                self.assertIn(thread,self.cli.call_args.args)
                self.assertIn("resume",self.cli.call_args.args)
            else:
                review.stdin.write.assert_not_called()
            self.assertIn(LUNA, self.cli.call_args_list[1].args)
            self.assertIn("read-only", self.cli.call_args.args)
            self.assertEqual(self.cli.call_args.kwargs["cwd"], runtime.ROOT / "Projects/OkxWaveLab")
            prompt = child.stdin.write.call_args.args[0].decode()
            self.assertIn("cite source", prompt)
            self.assertNotIn("$ancalimon-orchestra", prompt)

    async def test_bad_plan_or_runtime_stops_before_dispatch(self):
        for answer in (plan(effort="high"), plan(model=SOL, effort="ultra"),
                       plan(file="server.py"), '{"lanes":', plan()):
            self.cli.return_value = reply(answer)
            self.runtime.return_value = None if answer == plan() else (SOL, "medium")
            root = await self.launch("orchestra")
            self.assertEqual(root["status"], "error")
            self.assertEqual(len(root["lanes"]), 1)

    async def test_controlled_write_is_one_session(self):
        for mode, options in [("direct", {}), ("orchestra", {"merge": "auto"})]:
            proc = reply("changed")
            self.cli.return_value = proc
            with patch.object(s, "Integration", autospec=True) as integration_class:
                job = integration_class.return_value
                job.folder = runtime.ROOT / ".runtime" / "fixture"
                job.collect.return_value = "commit"
                with patch.object(integration.Path, "exists", return_value=True):
                    root = await self.launch(mode, write=True, file="Fleet.tsx", **options)
                job.prepare.assert_awaited_once_with(1)
                job.collect.assert_awaited_once_with(root["lanes"][0], "Fleet.tsx")
                job.merge.assert_awaited_once_with(["commit"])
            self.assertEqual(root["merge"], options.get("merge", "manual"))
            self.assertEqual(root["status"], "done")
            self.assertEqual(len(root["lanes"]), 1)
            self.assertEqual(self.cli.call_args.kwargs["cwd"], job.folder / "1")
            self.assertIn("workspace-write", self.cli.call_args.args)
            self.assertNotIn("--approve-for-me", self.cli.call_args.args)
            prompt = proc.stdin.write.call_args.args[0].decode()
            self.assertIn("Lab/Frontend/Fleet.tsx", prompt)
            self.assertEqual("$ancalimon-orchestra" in prompt, mode == "orchestra")
            self.cli.assert_awaited_once()
            self.cli.reset_mock()

    async def test_unverified_write_stops_before_collect(self):
        self.cli.return_value = reply("changed")
        self.runtime.return_value = None
        with patch.object(s, "Integration", autospec=True) as integration_class:
            job = integration_class.return_value
            job.folder = runtime.ROOT / ".runtime" / "fixture"
            root = await self.launch(write=True, file="server.py", merge="auto")
            self.assertEqual(root["status"], "error")
            job.collect.assert_not_awaited()
            job.merge.assert_not_awaited()


class LauncherIntegrationTests(unittest.IsolatedAsyncioTestCase):
    def test_local_catalog(self):
        cache = Mock()
        cache.read_text.return_value = json.dumps({"models": [
            dict(slug=SOL, supported_reasoning_levels=[{"effort": "medium"}, {"effort": "persistent"}]),
            dict(slug="unknown", supported_reasoning_levels=["low"]),
            dict(slug=LUNA, supported_reasoning_levels=["low", "ultra"]), None]})
        self.assertEqual(launcher.catalog(cache, runtime.MODELS), {SOL: ["medium"], LUNA: ["low"]})
        cache.read_text.return_value = "{"
        self.assertEqual(launcher.catalog(cache, runtime.MODELS), {})
        cache.read_text.side_effect = FileNotFoundError()
        self.assertEqual(launcher.catalog(cache, runtime.MODELS), {})

    async def test_manual_retains_tested_candidate(self):
        job = integration.Integration(dict(id=1, merge="manual"), Mock())
        job.test = AsyncMock()
        with patch.object(integration, "git", side_effect=["", "tested", ""]) as git:
            await job.merge(["commit"])
        self.assertEqual(job.run["candidate"], "tested")
        self.assertNotIn("merged", job.run)
        self.assertEqual(git.await_count, 3)
        job.test.assert_awaited_once_with(job.target, "Birleşik sürüm")

    async def test_auto_fast_forwards_only_tested_candidate(self):
        job = integration.Integration(dict(id=1, merge="auto"), Mock())
        job.base = "base"
        job.clean_base = AsyncMock(return_value="base")
        job.test = AsyncMock()
        outputs = ["", "verified", "", "", "verified", "", ""]
        with patch.object(integration, "git", side_effect=outputs) as git:
            await job.merge(["commit"])
        job.test.assert_awaited_once_with(job.target, "Birleşik sürüm")
        self.assertEqual(git.await_args_list[3].args, (runtime.ROOT, "merge", "--ff-only", "verified"))
        self.assertEqual(job.run["merged"], "verified")

    async def test_logical_file_in_both_layouts(self):
        job = integration.Integration(dict(id=1), Mock())
        job.base = "base"
        for path in ["main.tsx", "Lab/Frontend/main.tsx"]:
            outputs = ["base", path, "", "", "", "", "commit", path, "1\t0\t" + path, "patch"]
            with (patch.object(integration, "git", side_effect=outputs) as git,
                  patch.object(Path, "exists", return_value="/" in path),
                  patch.object(Path, "is_file", return_value=True)):
                await job.collect(dict(lane="1", role="UI"), "main.tsx")
            self.assertEqual(git.await_args_list[4].args[1:], ("add", "--", path))
            self.assertEqual(integration.source_path(runtime.ROOT, "server.py"), "server.py")
