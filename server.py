import asyncio
import os
from contextlib import asynccontextmanager
import json
import re
import secrets
import shutil
import sqlite3
import time
from pathlib import Path
from typing import Literal
from uuid import UUID

import uvicorn
from Lab.Backend.Fleet.integration import ALLOWED, Integration, scopes, source_map, source_path
from Lab.Backend import launcher
from Lab.Backend.Brain import memory
from Lab.Backend.Brain import brain_view
from Lab.Backend.Telemetry import collector as telemetry
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".runtime"
STATE.mkdir(exist_ok=True)
HOST = "127.0.0.1:8741"
MODEL = "gpt-6.2-sol"
AUTO_EFFORTS = ("low", "medium", "high", "xhigh", "max")
MODELS = {
    "gpt-6.3-astra": AUTO_EFFORTS + ("ultra", "persistent"),
    MODEL: AUTO_EFFORTS + ("ultra",),
    "gpt-6-luna": AUTO_EFFORTS,
}


def validate_route(model, effort, *, automatic=False):
    if not isinstance(model, str) or effort not in MODELS.get(model, ()):
        raise ValueError("Geçersiz model veya akıl yürütme düzeyi")
    if automatic and effort not in AUTO_EFFORTS:
        raise ValueError("Bu düzey yalnızca açık seçimle kullanılabilir")


def limit(name, default):
    try:
        return max(1, min(20, int(os.getenv(name, default))))
    except ValueError:
        return default


MAX_LANES = limit("FLEET_MAX_LANES", 20)
MAX_WRITERS = min(len(ALLOWED), MAX_LANES)


def capacity():
    # Reserve a logical core and headroom for the browser, OS and build.
    available = 2
    if os.name == "nt":
        import ctypes
        stats = (ctypes.c_ulonglong * 8)()
        stats[0] = ctypes.sizeof(stats)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stats)):
            available = max(1, (stats[2] // (1024 ** 2) - 2048) // 1024)
    return max(1, min(limit("FLEET_CONCURRENCY", 6), (os.cpu_count() or 2)-1, available))


def validate(plan, write, default_model=MODEL, *, automatic=False):
    if not isinstance(plan, dict) or set(plan) != {"reason", "lanes"}:
        raise ValueError("Geçersiz plan")
    items = plan.get("lanes")
    if not isinstance(items, list) or not 1 <= len(items) <= (MAX_WRITERS if write else MAX_LANES):
        raise ValueError("Geçersiz ajan sayısı")
    def check(row, key, size):
        value = row.get(key) if isinstance(row, dict) else None
        if not isinstance(value, str) or not value.strip() or len(value) > size:
            raise ValueError("Geçersiz plan alanı: " + key)
        return " ".join(value.casefold().split())
    check(plan, "reason", 600)
    tasks = set()
    for item in items:
        check(item, "role", 48)
        task = check(item, "task", 1200)
        allowed = {"role", "task", "model", "effort"}
        if write:
            allowed.add("file")
        if task in tasks or set(item) - allowed:
            raise ValueError("Tekrarlanan görev veya geçersiz görev alanı")
        validate_route(item.get("model", default_model), item.get("effort"), automatic=automatic)
        if write:
            check(item, "file", 48)
        tasks.add(task)
    if write:
        scopes(plan)


key = secrets.token_urlsafe()
@asynccontextmanager
async def lifespan(application):
    await resume_publications()
    yield
    if worker and not worker.done():
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
    pending = list(publications.values())
    for task in pending:
        task.cancel()
    await asyncio.gather(*pending, return_exceptions=True)


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
db = sqlite3.connect(STATE / "fleet.db")
db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, data TEXT)")
runs = [json.loads(row[0]) for row in db.execute("SELECT data FROM runs ORDER BY id DESC LIMIT 20")]
revision = 1
worker = None
active_processes = {}
publications = {}
db.execute("CREATE TABLE IF NOT EXISTS publications (id INTEGER PRIMARY KEY, data TEXT)")


def memory_state(run_id):
    row = db.execute("SELECT data FROM publications WHERE id=?", (run_id,)).fetchone()
    return json.loads(row[0]) if row else None


def enqueue(run, confirmed=None):
    global revision
    rid = run["id"]
    record = memory_state(rid) or {"id": rid, "status": "queued", "merged": run.get("merged")}
    if confirmed:
        record.setdefault("confirmed",confirmed)
    if record["status"] == "saved" or rid in publications:
        return

    def save():
        global revision
        with db:
            db.execute("INSERT OR REPLACE INTO publications VALUES (?,?)", (rid, json.dumps(record)))
        revision += 1

    async def process():
        try:
            await memory.publish(run, record, save)
        finally:
            publications.pop(rid, None)

    record["status"] = "queued"
    save()
    publications[rid] = asyncio.create_task(process())


async def resume_publications():
    for (raw,) in db.execute("SELECT data FROM runs").fetchall():
        run = json.loads(raw)
        state = memory_state(run["id"])
        if memory.eligible(run) or (state and state.get("confirmed") and memory.can_confirm(run)):
            if (state and state["status"] not in ("saved", "blocked")) or (not state and run.get("auto_memory")):
                enqueue(run)


def clean(text, size=6000):
    text = re.sub(r"(?i)(?:sk-[\w-]{12,}|gh[pousr]_\w+|bearer\s+\S+|(?:password|token|secret|api[_-]?key)\s*[:=]\s*\S+)", "[gizlendi]", str(text))
    return text[:size]


def emit(run, kind, message):
    global revision
    now = int(time.time()*1000)
    root = next(r for r in runs if r["id"] == run["id"])
    event = [now, kind, clean(message), run.get("lane", "fleet")]
    root["events"].append(event)
    if len(root["events"]) > 500:
        # Preserve transitions, ownership and Git evidence for replay.
        discard = next((i for i, e in enumerate(root["events"])
                        if e[1] in ("tool", "agent", "system", "warn")), 0)
        root["events"].pop(discard)
    if run is not root:
        run["latest"] = event
    if run["status"] in ("done", "error"):
        run["end"] = now
    with db:
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (root["id"], json.dumps(root)))
    revision += 1


def finish(run, ok, msg):
    run["status"] = "done" if ok else "error"
    emit(run, "done" if ok else "error", msg)


for previous in runs:
    if previous["status"] == "running":
        for lane in previous.get("lanes", []):
            if lane["status"] in ("running", "queued"):
                finish(lane, False, "Bağlantı kesildi")
        finish(previous, False, "Servis yeniden başladı. Süreç sonucu bilinmiyor.")


@app.middleware("http")
async def local(req: Request, call_next):
    if req.headers.get("host") != HOST or req.headers.get("origin", "http://"+HOST) != "http://"+HOST:
        return Response(status_code=403)
    if req.method != "GET" and req.headers.get("x-fleet") != key:
        return Response(status_code=403)
    res = await call_next(req)
    res.headers["X-Frame-Options"] = "DENY"
    res.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
    res.headers["Cache-Control"] = "no-store"
    return res


@app.get("/history")
async def history():
    return [dict(id=r["id"], task=r["task"], start=r["start"], end=r.get("end"), status=r["status"],
                 agents=[{k:a.get(k) for k in ("role","start","end","status")} for a in r.get("lanes", [r])])
            for (raw,) in db.execute("SELECT data FROM runs ORDER BY id DESC")
            for r in [json.loads(raw)]]


@app.get("/brain/catalog")
def brain_catalog(req: Request):
    if req.headers.get("x-fleet") != key:
        raise HTTPException(403)
    try:
        return brain_view.BrainReader().catalog()
    except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
        raise HTTPException(503, "Brain verileri okunamadı. Yerel kasa ve runtime bağlantısını kontrol edin.")


@app.get("/brain/source/{note_id}")
def brain_source(note_id: str, req: Request):
    if req.headers.get("x-fleet") != key:
        raise HTTPException(403)
    try:
        note = brain_view.BrainReader().detail(note_id)
    except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
        raise HTTPException(503, "Brain kaynağı okunamadı.")
    if note is None:
        raise HTTPException(404, "Kaynak bulunamadı.")
    return note


@app.get("/memory")
async def memory_list():
    return [json.loads(raw) for raw, in db.execute("SELECT data FROM publications ORDER BY id DESC")]


class Confirmation(BaseModel):
    summary: str = Field(min_length=3, max_length=500)


@app.post("/memory/{run_id}")
async def request_memory(run_id: int, confirmation: Confirmation | None = None):
    run = await historical_run(run_id)
    if memory.can_confirm(run):
        if not confirmation:
            raise HTTPException(422, "Doğrulanmış özet gerekli.")
        try:
            summary = memory.prose(confirmation.summary)
        except memory.Hold as exc:
            raise HTTPException(422, str(exc)) from exc
        previous = memory_state(run_id)
        if previous and previous.get("confirmed") != summary:
            raise HTTPException(409, "Farklı bir özet zaten kaydedilmiş.")
        enqueue(run, summary)
        return memory_state(run_id)
    if not memory.eligible(run):
        raise HTTPException(409, "Doğrulanmış bir birleşim gerekli.")
    enqueue(run)
    return memory_state(run_id)


@app.get("/history/{run_id}")
async def historical_run(run_id: int):
    row = db.execute("SELECT data FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        raise HTTPException(404)
    return controls(json.loads(row[0]))


def controls(root):
    for agent in root.get("lanes", [root]):
        proc = active_processes.get((root["id"], agent.get("lane", "fleet")))
        agent["can_stop"] = bool(proc and proc.returncode is None and not agent.get("cancelled"))
        agent["can_resume"] = bool(not root.get("write") and not agent.get("supplied")
            and agent.get("persistent") and agent.get("process_exited")
            and agent.get("thread") and agent["status"] in ("done", "error"))
    return root


@app.get("/events")
async def events():
    async def stream():
        seen = -1
        while True:
            if seen != revision:
                seen = revision
                snapshot = [controls(r) for r in json.loads(json.dumps(runs))]
                data = json.dumps(dict(key=key, runs=snapshot, model=MODEL, models=MODELS, max_lanes=MAX_LANES, max_writers=MAX_WRITERS,
                                       memory=[m for r in runs if (m := memory_state(r["id"]))]))
                yield f"id: {seen}\ndata: {data}\n\n"
            else:
                yield ": ping\n\n"
            await asyncio.sleep(.35)
    return StreamingResponse(stream(), media_type="text/event-stream")


def ingest(run, obj):
    typ = obj.get("type")
    if typ == "thread.started":
        run["thread"] = obj.get("thread_id")
        if run.get("resume_from") and run["thread"] != run["resume_from"]:
            run["failed"] = True
        emit(run, "system", "Codex oturumu açıldı")
    elif typ == "turn.started":
        emit(run, "agent", "Ajan görevi aldı")
    elif typ in ("item.started", "item.completed"):
        item = obj.get("item", {})
        if item.get("type") == "command_execution":
            cmd = item.get("command", "")
            if typ == "item.started":
                emit(run, "tool", cmd)
            else:
                code = item.get("exit_code")
                run["commands"].append(dict(command=clean(cmd), code=code))
                emit(run, "tool" if code == 0 else "warn", f"Komut sona erdi · çıkış {code}")
                if code != 0:
                    output = str(item.get("aggregated_output") or "").casefold()
                    if any(marker in output for marker in (
                        "helper_unknown_error", "setup refresh had errors",
                        "windows sandbox failed", "codex-windows-sandbox-setup",
                    )):
                        run["failed"] = True
                        run["failure_kind"] = "windows_sandbox"
                        emit(run, "error", "Windows sandbox başlatılamadı. Dizin izinlerini ve Codex sandbox kaydını denetleyin.")
        elif item.get("type") == "file_change":
            for change in item.get("changes", []):
                emit(run, "edit", f"{change.get('kind')} · {change.get('path')}")
        elif item.get("type") == "agent_message" and typ == "item.completed":
            message = item.get("text", "")
            if run.get("mode") in ("direct", "orchestra"):
                run["result"] = clean(message, launcher.TEXT_LIMIT)
            elif run.get("lane") == "lead":
                run["result"] = clean(message, 40000)
            else:
                run["result"] = clean(message)
            planning = run.get("lane") == "lead" and run.get("mode") != "orchestra"
            emit(run, "agent", "İş bölümü hazırlanıyor" if planning else run["result"][:220])
    elif typ == "turn.completed":
        run["usage"] = obj.get("usage") or {}
        run["complete"] = True
        emit(run, "system", "Ajan yanıtı alındı")
    elif typ in ("turn.failed", "error"):
        run["failed"] = True
        emit(run, "error", obj.get("message") or obj.get("error") or typ)
    elif typ not in ("item.updated", "turn.updated"):
        emit(run, "warn", "Tanımsız olay · " + str(typ))


def fleet_prompt(run, workspace, planner):
    prompt = ("You are a single read-only Fleet delegate. Do not delegate, use memory, "
              "change files, use network or read secrets. Inspect only project source files "
              "in current folder. Use short shell commands. Answer in Turkish in 2-4 short "
              "plain text bullets with filenames and findings, no markdown formatting. Task: " + run["task"])
    if planner:
        write = run.get("write")
        count = MAX_WRITERS if write else MAX_LANES
        scope = ("Implementation only. One distinct allowed file per worker, never add unrelated edits. "
                 "main.tsx: header, dialog, logs, replay. Fleet.tsx: cards/chart. style.css and "
                 "fleet.css: styling. server.py: API." if write else
                 "Read-only review only. Inspect relevant project sources, no changes.")
        prompt = (f"Plan only. No tools, delegation or memory. Choose the smallest sufficient set of "
                  f"1 to {count} independent tasks for AncalimonFleet. One for a focused job. "
                  "Use multiple only for distinct scopes. Return Turkish JSON. Short reason, roles "
                  "under 22 chars, self-contained tasks with filenames, exclusions and acceptance "
                  "criteria. Select model and effort independently per task. Use gpt-6-luna for "
                  "bounded extraction and checks, gpt-6.2-sol for routine engineering and reviews, "
                  "gpt-6.3-astra for ambiguity, cross-cutting design and high-risk decisions. "
                  "Choose low for inventory, medium for routine tasks, high for complex work, "
                  "xhigh for difficult dependencies and max for the hardest reasoning. "
                  "Explain choices briefly in reason. " + scope +
                  (" Use logical file IDs in the file field." if write else "") + " Goal: " + run["task"])
    if workspace:
        prompt = ("You are one authorized implementation delegate, NOT the orchestrator. "
                  "Actually edit ONLY " + source_path(workspace, run["file"]) + " in this worktree. No other files, "
                  "no commits, delegation, memory, installs, network or secrets. Use apply_patch. "
                  "The parent handles Git, builds, browser tests and memory. Inspect only relevant "
                  "source. Preserve existing behavior. Report edits briefly in Turkish. Task: " + run["task"])
    if run.get("resume_from"):
        prompt = ("Continue the previous read-only task. No edits, delegation, network or memory. "
                  "Report the evidence and remaining findings. Task: " + run["task"])
    if not workspace:
        prompt = "Project paths: " + json.dumps(source_map(ROOT)) + "\n" + prompt
    return prompt


def local_models():
    return launcher.catalog(telemetry.home().parent / "models_cache.json", MODELS)


@app.get("/launcher")
def launcher_options():
    return dict(models=local_models(), files=sorted(ALLOWED),
                workspaces={"lab":"Ancalimon AI Lab", "okx":"OkxWaveLab"})


async def execute(run, workspace=None, *, assessment=None):
    proc = None
    process_key = (run["id"], run.get("lane", "fleet"))
    managed = run.get("mode") in ("direct", "orchestra")
    lead = run.get("lane") == "lead" and not run.get("resume_from")
    planner = lead and not managed
    try:
        if managed:
            folder = workspace or launcher.workspace(run["workspace"])
            if bool(workspace) != bool(run.get("write")):
                raise ValueError("Yazma için ayrı çalışma ağacı gerekli")
            routes = {}
            if lead:
                routes = {k: [e for e in levels if e in AUTO_EFFORTS]
                          for k, levels in local_models().items() if set(levels).intersection(AUTO_EFFORTS)}
            prompt = assessment or launcher.prompt(run, folder, routes, MAX_LANES)
            sandbox = ["--sandbox", "workspace-write" if workspace else "read-only"]
        else:
            folder = workspace or ROOT
            prompt = fleet_prompt(run, workspace, planner)
            sandbox = ["--approve-for-me"] if workspace else ["--sandbox", "read-only"]
        schema = "write-plan.json" if run.get("write") else "plan.json"
        cli = shutil.which("codex.exe") or shutil.which("codex")
        if not cli:
            raise RuntimeError("Codex CLI bulunamadı")
        proc = await asyncio.create_subprocess_exec(
            cli, "exec", "--skip-git-repo-check", *sandbox,
            "--color", "never", "--json", "-C", str(folder), "-m", run.get("model", MODEL),
            "-c", "model_reasoning_effort=" + run.get("effort", "medium"),
            *(["--output-schema", str(ROOT / "Lab/Backend/Schemas" / schema)] if planner else []),
            *(["resume", run["resume_from"]] if run.get("resume_from") else []),
            "-", cwd=folder,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=8*1024*1024)
        active_processes[process_key] = proc
        run["persistent"] = True
        emit(run, "system", "Yönetilen Codex süreci başladı")
        async with asyncio.timeout(600):
            proc.stdin.write(prompt.encode())
            await proc.stdin.drain()
            proc.stdin.close()
            while True:
                line = await asyncio.wait_for(proc.stdout.readline(), 240)
                if not line:
                    break
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise ValueError()
                except ValueError:
                    run["failed"] = True
                    emit(run, "warn", "Geçersiz JSONL satırı")
                    continue
                ingest(run, event)
            code = await proc.wait()
        run["process_exited"] = True
        if run.get("cancelled"):
            finish(run, False, "Ajan kullanıcı tarafından durduruldu.")
            return
        ok = code == 0 and run.get("complete") and run["result"] and not run.get("failed")
        if run.get("failure_kind") == "windows_sandbox":
            finish(run, False, "Windows sandbox hatası · komut çalıştırılamadı.")
            return
        if run.get("verify_runtime"):
            actual = await asyncio.to_thread(telemetry.runtime, run.get("thread"))
            run["verified"] = actual == (run["model"], run["effort"])
            if actual and not run["verified"]:
                run["observed_model"], run["observed_effort"] = actual
            if not run["verified"]:
                finish(run, False, "Model veya efor kaydı eksik ya da istekle uyuşmuyor.")
                return
        if ok and lead:
            plan = json.loads(run["result"]) if planner else launcher.optional_plan(run["result"])
            if planner or plan is not None:
                validate(plan, run.get("write"), run.get("model", MODEL), automatic=True)
                if managed:
                    for item in plan["lanes"]:
                        launcher.check_route(routes, item.get("model"), item["effort"])
                run["plan"] = plan
                run["result"] = plan["reason"]
        finish(run, ok, ("Plan hazır · " + run["result"] if lead and "plan" in run else "Çalışma tamamlandı") if ok else f"Eksik veya hatalı CLI yanıtı · çıkış {code}. Codex oturumunu kontrol edin.")
    except (Exception, asyncio.CancelledError) as exc:
        if proc and proc.returncode is None:
            try:
                await terminate_owned(proc)
            except (OSError, TimeoutError):
                emit(run, "warn", "Süreç sonlandırması doğrulanamadı")
        if proc and proc.returncode is not None:
            run["process_exited"] = True
        finish(run, False, "Ajan kullanıcı tarafından durduruldu." if run.get("cancelled")
               else f"Çalışma kesildi · {type(exc).__name__} {exc}")
    finally:
        active_processes.pop(process_key, None)


async def terminate_owned(proc):
    """Terminate only a live process launched by this service."""
    if proc.returncode is not None:
        return
    if os.name == "nt":
        killer = await asyncio.create_subprocess_exec(
            "taskkill.exe", "/PID", str(proc.pid), "/T", "/F",
            stdout=asyncio.subprocess.DEVNULL, stderr=asyncio.subprocess.DEVNULL)
        code = await asyncio.wait_for(killer.wait(), 10)
        if code and proc.returncode is None:
            raise OSError("Windows süreç ağacı durdurulamadı")
    if proc.returncode is None:
        try:
            proc.kill()
        except ProcessLookupError:
            pass
    await asyncio.wait_for(proc.wait(), 10)


def run_agent(root, lane):
    return next((a for a in root.get("lanes", [root])
                 if a.get("lane", "fleet") == lane), None)


@app.post("/runs/{run_id}/agents/{lane}/stop")
async def stop_agent(run_id: int, lane: str):
    root = next((r for r in runs if r["id"] == run_id), None)
    agent = run_agent(root, lane) if root else None
    proc = active_processes.get((run_id, lane))
    if not agent or agent["status"] != "running" or not proc or proc.returncode is not None:
        raise HTTPException(409, "Durdurulabilecek etkin panel süreci yok")
    if agent.get("cancelled"):
        raise HTTPException(409, "Durdurma zaten istendi")
    agent["cancelled"] = True
    emit(agent, "warn", "Kullanıcı ajanı durduruyor")
    try:
        await terminate_owned(proc)
    except (OSError, TimeoutError):
        agent["cancelled"] = False
        emit(agent, "warn", "Süreç sonlandırması doğrulanamadı")
        raise HTTPException(409, "Sonlandırma doğrulanamadı")
    return {"id": run_id, "lane": lane}


@app.post("/runs/{run_id}/agents/{lane}/resume")
async def resume_agent(run_id: int, lane: str):
    global worker
    if worker and not worker.done():
        raise HTTPException(409, "Önce etkin görev tamamlanmalı")
    root = await historical_run(run_id)
    agent = run_agent(root, lane)
    if (not agent or root.get("write") or agent.get("supplied")
            or agent.get("status") not in ("done", "error")
            or not agent.get("persistent") or not agent.get("process_exited")
            or not telemetry.uid(agent.get("thread"))):
        raise HTTPException(409, "Bu oturum güvenli salt okunur devam için uygun değil")
    model, effort = agent.get("model"), agent.get("effort")
    try:
        validate_route(model, effort)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc
    actual = await asyncio.to_thread(telemetry.runtime, agent["thread"])
    if actual != (model, effort):
        raise HTTPException(409, "Oturum model ve eforu doğrulanamadı")
    # Await above may yield to another request. Recheck before reserving the worker.
    if worker and not worker.done():
        raise HTTPException(409, "Başka bir görev başladı")
    latest = runs[0]["id"] if runs else 0
    for (raw,) in db.execute("SELECT data FROM runs WHERE id > ?", (run_id,)):
        existing = json.loads(raw)
        for prior in existing.get("lanes", [existing]):
            if prior.get("resume_from") == agent["thread"] and prior["id"] > run_id:
                raise HTTPException(409, "En son devam kaydını kullanın")
    run = dict(id=latest+1, task=agent["task"], model=model, effort=effort,
               status="running", start=int(time.time()*1000), events=[], commands=[],
               result="", resume_from=agent["thread"], resumed_run=run_id,
               verify_runtime=True, write=False)
    if root.get("conductor"):
        run["conductor"] = root["conductor"]
    if root.get("mode") in ("direct", "orchestra"):
        run.update(mode=root["mode"], workspace=root["workspace"],
                   criteria=root["criteria"], brain_read=agent["brain_read"])
    runs.insert(0, run)
    del runs[20:]
    emit(run, "system", "Codex oturumu UUID ile sürdürülüyor")
    worker = asyncio.create_task(execute(run))
    return {"id": run["id"]}


def new_lane(root, lane, role, task, effort="medium", model=MODEL):
    agent = dict(id=root["id"], lane=lane, role=role, task=task,
                 start=int(time.time()*1000), status="running" if lane == "lead" else "queued",
                 model=model, effort=effort, commands=[], result="")
    agent["verify_runtime"] = root.get("verify_runtime", False)
    if root.get("mode") in ("direct", "orchestra"):
        agent.update(mode=root["mode"], workspace=root["workspace"],
                     criteria=root["criteria"], brain_read=root["brain_read"], write=root["write"])
    root["lanes"].append(agent)
    emit(agent, "assign", f"{role} · {task}")
    return agent


async def dispatch(children, job):
    slots = asyncio.Semaphore(capacity())
    start_lock = asyncio.Lock()
    last = None

    async def worker(agent):
        nonlocal last
        async with slots:
            async with start_lock:
                if last is not None and not any(a["status"] == "error" and not a.get("cancelled") for a in children):
                    await asyncio.sleep(max(0, 2 - (time.monotonic() - last)))
                if any(a["status"] == "error" and not a.get("cancelled") for a in children):
                    finish(agent, False, "Önceki hata nedeniyle başlatılmadı")
                    return
                last = time.monotonic()
                agent["start"] = int(time.time()*1000)
                agent["status"] = "running"
                emit(agent, "start", agent["model"] + " · " + agent["effort"])
            await execute(agent, job.folder / agent["lane"] if job else None)

    async with asyncio.TaskGroup() as group:
        for agent in children:
            group.create_task(worker(agent))


async def fleet_lead(root, supplied, model):
    role = "Orchestra" if root.get("mode") == "orchestra" else "Hazır plan" if supplied else "Ana ajan"
    lead = new_lane(root, "lead", role, root["task"], root.get("effort", "medium"), model)
    lead["write"] = root.get("write", False)
    if supplied is None:
        await execute(lead)
    else:
        # Keep the plan record for replay and verified publication without launching a lead.
        lead.update(supplied=True, plan=supplied, result=supplied["reason"])
        finish(lead, True, "Hazır plan · " + supplied["reason"])
    if lead["status"] != "done":
        finish(root, False, "Plan alınamadı. Alt ajanlar başlatılmadı.")
    elif "plan" not in lead and root.get("mode") == "orchestra":
        root["result"] = lead["result"]
        finish(root, True, "Orchestra görevi tamamladı")
    else:
        return lead["plan"]["lanes"]


async def assess(root, children):
    """Resume the verified planner once after successful independent work."""
    lead = root["lanes"][0]
    prompt = launcher.assessment(children)
    for key in ("end","complete","process_exited","verified","usage"):
        lead.pop(key, None)
    lead.update(status="running", result="", resume_from=lead["thread"])
    emit(lead,"stage","Conductor · kabul kriterleri denetleniyor")
    await execute(lead, assessment=prompt)
    if lead["status"] != "done":
        return False
    verdict = json.loads(lead["result"])
    if (not isinstance(verdict,dict) or verdict.get("decision") not in ("accepted","rejected")
            or not isinstance(verdict.get("summary"),str) or not verdict["summary"].strip()):
        raise ValueError("Conductor kabul yanıtı geçersiz")
    root["decision"] = verdict["decision"]
    root["result"] = lead["result"] = clean(verdict["summary"],launcher.TEXT_LIMIT)
    return root["decision"]=="accepted"


async def fleet(root, supplied=None):
    try:
        job = Integration(root, emit) if root.get("write") else None
        model = root.get("model", MODEL)
        single_write = job is not None and root.get("mode") in ("direct", "orchestra")
        if single_write:
            items = [dict(role=root["mode"].title(), task=root["task"], file=root["file"],
                          model=model, effort=root["effort"])]
        else:
            if job:
                job.log("stage", "Hazır plan" if supplied else "Planlama · ana ajan")
            items = await fleet_lead(root, supplied, model)
            if items is None:
                return
        if job:
            await job.prepare(len(items))
            job.log("stage", f"Kodlama · {len(items)} ayrı Git çalışma alanı")
        children = []
        for i, item in enumerate(items, 1):
            a = new_lane(root, str(i), item["role"], item["task"], item["effort"],
                         item.get("model", model))
            if job:
                a["file"] = item["file"]
                emit(a, "edit", "Dosya sorumluluğu · " + a["file"])
            children.append(a)
        await dispatch(children, job)
        ok = all(a["status"] == "done" for a in children)
        if ok and root.get("mode")=="orchestra" and not job:
            ok = await assess(root, children)
            finish(root, ok, "Conductor sonuçları kabul etti" if ok else "Kabul doğrulanamadı. Ajan raporları korundu.")
            return
        if single_write:
            root["result"] = children[0]["result"]
        else:
            # Complete reports remain on the cards. Keep the coordinator summary bounded.
            root["result"] = "\n\n".join(
                a["role"] + "\n" + a["result"][:max(200, 4800 // len(children))]
                for a in children if a["status"] == "done")
        if ok and job:
            job.log("stage", "Fark kontrolü · dosya sahipliği")
            commits = [await job.collect(a, a["file"]) for a in children]
            await job.merge(commits)
        summary = "Birleştirme ve test tamamlandı" if job else f"{len(children)} rapor alındı"
        if job and root.get("merge") == "manual":
            summary = "Testler geçti · dal elle birleştirme için hazır"
        finish(root, ok, summary if ok else "En az bir ajan tamamlayamadı. Mevcut raporlar korundu.")
        if ok and job and root.get("auto_memory") and memory.eligible(root):
            enqueue(root)
    except (Exception, asyncio.CancelledError) as exc:
        if root.get("write") and root.get("candidate") and root.get("tests") == "failed":
            root["decision"] = "rejected"
        for lane in root["lanes"]:
            if lane["status"] in ("running", "queued"):
                finish(lane, False, "Dağıtım kesildi")
        finish(root, False, f"Dağıtım kesildi · {type(exc).__name__} · {exc}")


class Task(BaseModel):
    task: str = Field(min_length=3, max_length=launcher.TEXT_LIMIT)
    mode: Literal["fleet", "orchestra", "direct"] = "fleet"
    workspace: Literal["lab", "okx"] = "lab"
    criteria: str = Field(default="", max_length=launcher.TEXT_LIMIT)
    brain_read: StrictBool = False
    save_summary: StrictBool = False
    file: str = ""
    merge: Literal["manual", "auto"] = "manual"
    parallel: bool = False
    write: bool = False
    auto_memory: bool = False
    model: str = MODEL
    effort: str = "medium"
    conductor: UUID | None = None
    plan: dict | None = None


@app.post("/runs")
async def start(payload: Task):
    global worker
    if worker and not worker.done():
        raise HTTPException(409)
    managed = payload.mode != "fleet"
    if len(payload.task.strip()) < 3 or (not managed and payload.write and not payload.parallel):
        raise HTTPException(422)
    try:
        validate_route(payload.model, payload.effort)
        if managed:
            launcher.validate(payload, local_models())
        elif payload.workspace != "lab":
            raise ValueError("Fleet yalnız Lab projesinde çalışır")
        if payload.plan is not None:
            if not payload.parallel:
                raise ValueError("Hazır plan için paralel çalışma gerekli")
            validate(payload.plan, payload.write, payload.model)
            # Redact user-supplied plan text before persistence or dispatch.
            for item in payload.plan["lanes"]:
                for field in ("role", "task"):
                    item[field] = clean(item[field])
            payload.plan["reason"] = clean(payload.plan["reason"])
            validate(payload.plan, payload.write, payload.model)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    run = dict(model=payload.model, effort=payload.effort, mode=payload.mode,
               id=runs[0]["id"]+1 if runs else 1, task=clean(payload.task.strip(), launcher.TEXT_LIMIT),
               status="running", start=int(time.time()*1000), events=[], commands=[], result="")
    if managed:
        run.update(workspace=payload.workspace, save_summary=payload.save_summary, criteria=clean(payload.criteria, launcher.TEXT_LIMIT),
                   brain_read=payload.brain_read, file=payload.file if payload.write else "",
                   merge=payload.merge, verify_runtime=True)
    if payload.conductor is not None:
        run["verify_runtime"] = True
        run["conductor"] = str(payload.conductor)
    runs.insert(0, run)
    del runs[20:]
    use_lanes = (payload.mode == "orchestra" or payload.write) if managed else payload.parallel
    if use_lanes:
        run["lanes"] = []
    run["write"] = payload.write
    run["auto_memory"] = payload.write and payload.auto_memory
    label = payload.mode.title() if managed else "AncalimonFleet"
    emit(run, "system", "codex exec · " + ("kod yazma" if payload.write else "salt okunur") + " · " + label)
    worker = asyncio.create_task(fleet(run, payload.plan) if use_lanes else execute(run))
    return {"id": run["id"]}


telemetry_refresh_lock = asyncio.Lock()
telemetry_refreshed = 0.0
telemetry_unavailable = []


def refresh_live_telemetry():
    with sqlite3.connect(STATE / "fleet.db", timeout=5) as connection:
        return telemetry.refresh_registered(connection, telemetry.home())


@app.get("/telemetry")
async def telemetry_summary():
    global telemetry_refreshed, telemetry_unavailable
    # Refresh registered sessions while the live view is open. Use a separate
    # connection so filesystem scanning never blocks the SSE event loop.
    if db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_sessions'").fetchone():
        async with telemetry_refresh_lock:
            if time.monotonic() - telemetry_refreshed >= 5:
                try:
                    telemetry_unavailable = await asyncio.to_thread(refresh_live_telemetry)
                except (OSError, sqlite3.Error):
                    telemetry_unavailable = ["unavailable"]
                telemetry_refreshed = time.monotonic()
    return {**telemetry.summary(db), "refresh_unavailable": len(telemetry_unavailable)}


app.mount("/", StaticFiles(directory=ROOT / "dist", html=True))
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8741, access_log=False)
