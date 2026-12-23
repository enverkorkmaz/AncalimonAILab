import json
import asyncio
import sys
import sqlite3
import unittest
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

from pydantic import ValidationError

from Lab.Backend import api
from Lab.Backend.Fleet import runtime

app = api.create_app()
s = app.state.lab


ASTRA = "gpt-6.3-astra"
SOL = "gpt-6.2-sol"
LUNA = "gpt-6-luna"


def plan(**fields):
    lane = {"role": "Review", "task": "Check API", "model": LUNA, "effort": "low"}
    return {"reason": "Review only", "lanes": [{**lane, **fields}]}


class RoutingTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.execute("CREATE TABLE runs (id INTEGER PRIMARY KEY, data TEXT)")
        self.enterContext(patch.multiple(s, runs=[], worker=None, db=db, active_processes={}))

    def test_routes_and_schema(self):
        for model, count in [(ASTRA, 7), (SOL, 6), (LUNA, 5)]:
            for i, effort in enumerate(
                ("low", "medium", "high", "xhigh", "max", "ultra", "persistent")
            ):
                if i < count:
                    s.validate_route(model, effort)
                else:
                    with self.assertRaises(ValueError):
                        s.validate_route(model, effort)
                if i >= 5:
                    with self.assertRaises(ValueError):
                        s.validate(
                            plan(model=model, effort=effort), False, automatic=True
                        )
        for filename in ("plan.json", "write-plan.json"):
            lane = json.loads((runtime.ROOT / "Lab/Backend/Schemas" / filename).read_text())["properties"]["lanes"][
                "items"
            ]
            self.assertIn("model", lane["required"])
            self.assertEqual(set(lane["properties"]["model"]["enum"]), set(runtime.MODELS))
            self.assertEqual(lane["properties"]["effort"]["enum"], list(runtime.AUTO_EFFORTS))

    async def test_reject_before_start(self):
        with self.assertRaises(ValidationError):
            api.Task(task="test", conductor="not-a-session")
        for fields in (
            {"model": "bad"},
            {"effort": "persistent"},
            {"plan": plan(), "parallel": False},
            {"plan": plan(file="main.tsx")},
            {"plan": plan(model=[])},
            {"plan": plan(effort="ultra")},
            {"plan": plan(), "write": True},
            {"plan": plan(file="../server.py"), "write": True},
        ):
            with self.assertRaises(api.HTTPException) as error:
                await s.start(api.Task(task="test", **{"parallel": True, **fields}))
            self.assertEqual(error.exception.status_code, 422)
        self.assertFalse(s.runs)
        self.assertIsNone(s.worker)

    async def test_supplied_plan(self):
        conductor = str(uuid4())
        with patch.object(
            s, "execute", side_effect=lambda a, _: s.finish(a, True, "ok")
        ) as execute:
            await s.start(
                api.Task(
                    task="test",
                    parallel=True,
                    conductor=conductor,
                    plan=plan(model=ASTRA, effort="persistent"),
                )
            )
            await s.worker
        execute.assert_awaited_once()
        root = s.runs[0]
        self.assertEqual(root["status"], "done")
        self.assertEqual(root["conductor"], conductor)
        self.assertTrue(root["lanes"][0]["supplied"])
        self.assertEqual(execute.await_args.args[0]["lane"], "1")
        self.assertEqual(execute.await_args.args[0]["effort"], "persistent")
        self.assertFalse(api.Task(task="test", parallel=True, write=True).auto_memory)

    async def test_sandbox_failure_even_when_cli_exits_zero(self):
        proc = Mock()
        proc.stdin.drain = AsyncMock()
        proc.wait = AsyncMock(return_value=0)
        proc.stdout.readline = AsyncMock(side_effect=[
            json.dumps({"type": "item.completed", "item": {
                "type": "command_execution", "command": "Get-Content README.md",
                "exit_code": 1, "aggregated_output": "helper_unknown_error: setup refresh had errors"
            }}).encode(),
            b'{"type":"item.completed","item":{"type":"agent_message","text":"Unable to inspect files"}}',
            b'{"type":"turn.completed"}', b""
        ])
        with (
            patch.object(runtime.shutil, "which", return_value="codex"),
            patch.object(runtime.asyncio, "create_subprocess_exec", return_value=proc),
        ):
            await s.start(api.Task(task="Inspect README"))
            await s.worker
        self.assertEqual(s.runs[0]["status"], "error")
        self.assertEqual(s.runs[0]["failure_kind"], "windows_sandbox")

    async def test_terminate_actual_owned_subprocess(self):
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-c", "import time; time.sleep(60)",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        try:
            await s.terminate_owned(proc)
            self.assertIsNotNone(proc.returncode)
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()

    async def test_stop_only_managed_process(self):
        root = dict(id=1, task="test", status="running", events=[], commands=[])
        s.runs.append(root)
        s.emit(root, "system", "start")
        with self.assertRaises(api.HTTPException):
            await s.stop_agent(1, "fleet")
        proc = Mock(returncode=None)
        s.active_processes[(1, "fleet")] = proc
        with patch.object(s, "terminate_owned", new=AsyncMock()) as stop:
            await s.stop_agent(1, "fleet")
            stop.assert_awaited_once_with(proc)
            self.assertTrue(root["cancelled"])
            with self.assertRaises(api.HTTPException):
                await s.stop_agent(1, "fleet")

    async def test_resume_preserves_identity_and_permissions(self):
        thread = str(uuid4())
        old = dict(id=1, task="read API", model=SOL, effort="low", status="error",
                   events=[], commands=[], persistent=True, process_exited=True,
                   thread=thread, read_only=True, write=False)
        s.runs.append(old)
        s.emit(old, "error", "stopped")
        def process(*args, **kwargs):
            proc = Mock()
            proc.stdin.drain = AsyncMock()
            proc.wait = AsyncMock(return_value=0)
            proc.stdout.readline = AsyncMock(side_effect=[
                json.dumps({"type":"thread.started","thread_id":thread}).encode(),
                b'{"type":"item.completed","item":{"type":"agent_message","text":"resumed"}}',
                b'{"type":"turn.completed"}', b""])
            return proc
        with (
            patch.object(runtime.shutil, "which", return_value="codex"),
            patch.object(runtime.asyncio, "create_subprocess_exec", side_effect=process) as cli,
            patch.object(runtime.telemetry, "runtime", return_value=(SOL, "low")),
        ):
            result = await s.resume_agent(1, "fleet")
            await s.worker
            self.assertEqual(result["id"], 2)
            self.assertEqual(s.runs[0]["status"], "done")
            self.assertEqual(s.runs[0]["thread"], thread)
            self.assertEqual(cli.call_args.args[-3:], ("resume", thread, "-"))
            self.assertIn("read-only", cli.call_args.args)
            self.assertIn("model_reasoning_effort=low", cli.call_args.args)
            with self.assertRaises(api.HTTPException):
                await s.resume_agent(1, "fleet")

    async def test_resume_reject_write_and_missing_session(self):
        old = dict(id=1, task="write", status="error", write=True, events=[], commands=[],
                   persistent=True, process_exited=True, thread=str(uuid4()))
        s.runs.append(old)
        s.emit(old, "error", "test")
        with self.assertRaises(api.HTTPException):
            await s.resume_agent(1, "fleet")
        old["write"] = False
        old["persistent"] = False
        s.emit(old, "error", "test")
        with self.assertRaises(api.HTTPException):
            await s.resume_agent(1, "fleet")

    async def test_runtime_mismatch(self):
        def process(*args, **kwargs):
            proc = Mock()
            proc.stdin.drain = AsyncMock()
            proc.wait = AsyncMock(return_value=0)
            proc.stdout.readline = AsyncMock(
                side_effect=[
                    b'{"type":"item.completed","item":{"type":"agent_message","text":"ok"}}',
                    b'{"type":"turn.completed"}',
                    b"",
                ]
            )
            return proc

        with (
            patch.object(runtime.shutil, "which", return_value="codex"),
            patch.object(
                runtime.asyncio, "create_subprocess_exec", side_effect=process
            ) as cli,
            patch.object(runtime.telemetry, "runtime", return_value=(LUNA, "low")),
        ):
            await s.start(
                api.Task(task="test", conductor=uuid4(), model=SOL, effort="medium")
            )
            await s.worker
            self.assertEqual(s.runs[0]["status"], "error")
            self.assertNotIn("--ephemeral", cli.await_args.args)
            self.assertFalse(
                (await s.telemetry_summary())["runs"][0]["agents"][0]["verified"]
            )

    async def test_cli_routes(self):
        def process(*args, **kwargs):
            proc = Mock()
            proc.stdin.drain = AsyncMock()
            proc.wait = AsyncMock(return_value=0)
            message = json.dumps(plan()) if "--output-schema" in args else "done"
            item = {"type": "agent_message", "text": message}
            proc.stdout.readline = AsyncMock(
                side_effect=[
                    json.dumps({"type": "item.completed", "item": item}).encode(),
                    b'{"type":"turn.completed"}',
                    b"",
                ]
            )
            return proc

        with (
            patch.object(runtime.shutil, "which", return_value="codex"),
            patch.object(
                runtime.asyncio, "create_subprocess_exec", side_effect=process
            ) as cli,
        ):
            for parallel in (False, True):
                await s.start(
                    api.Task(task="test", parallel=parallel, model=ASTRA, effort="xhigh")
                )
                await s.worker
                self.assertEqual(s.runs[0]["status"], "done")
        self.assertEqual(cli.await_count, 3)
        for call, model, effort in zip(
            cli.await_args_list, [ASTRA, ASTRA, LUNA], ["xhigh", "xhigh", "low"]
        ):
            self.assertNotIn("--ephemeral", call.args)
            self.assertEqual(call.args[call.args.index("-m") + 1], model)
            self.assertIn("model_reasoning_effort=" + effort, call.args)
