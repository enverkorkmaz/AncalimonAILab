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

import uvicorn
from integration import ALLOWED, Integration, scopes
import memory
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".runtime"
STATE.mkdir(exist_ok=True)
HOST = "127.0.0.1:8741"
MODEL = "gpt-6.2-sol"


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


def validate(plan, write):
    if not isinstance(plan, dict):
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
        if task in tasks or item.get("effort") not in ("low", "medium", "high"):
            raise ValueError("Tekrarlanan görev veya geçersiz akıl yürütme düzeyi")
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
publications = {}
db.execute("CREATE TABLE IF NOT EXISTS publications (id INTEGER PRIMARY KEY, data TEXT)")


def memory_state(run_id):
    row = db.execute("SELECT data FROM publications WHERE id=?", (run_id,)).fetchone()
    return json.loads(row[0]) if row else None


def enqueue(run):
    global revision
    rid = run["id"]
    record = memory_state(rid) or {"id": rid, "status": "queued", "merged": run["merged"]}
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
        if memory.eligible(run):
            state = memory_state(run["id"])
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


@app.get("/memory")
async def memory_list():
    return [json.loads(raw) for raw, in db.execute("SELECT data FROM publications ORDER BY id DESC")]


@app.post("/memory/{run_id}")
async def request_memory(run_id: int):
    run = await historical_run(run_id)
    if not memory.eligible(run):
        raise HTTPException(409, "Doğrulanmış bir birleşim gerekli.")
    enqueue(run)
    return memory_state(run_id)


@app.get("/history/{run_id}")
async def historical_run(run_id: int):
    row = db.execute("SELECT data FROM runs WHERE id=?", (run_id,)).fetchone()
    if not row:
        raise HTTPException(404)
    return json.loads(row[0])


@app.get("/events")
async def events():
    async def stream():
        seen = -1
        while True:
            if seen != revision:
                seen = revision
                data = json.dumps(dict(key=key, runs=runs, model=MODEL, max_lanes=MAX_LANES, max_writers=MAX_WRITERS,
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
        elif item.get("type") == "file_change":
            for change in item.get("changes", []):
                emit(run, "edit", f"{change.get('kind')} · {change.get('path')}")
        elif item.get("type") == "agent_message" and typ == "item.completed":
            message = item.get("text", "")
            if run.get("lane") == "lead":
                run["result"] = clean(message, 40000)
            else:
                run["result"] = clean(message)
            emit(run, "agent", "İş bölümü hazırlanıyor" if run.get("lane") == "lead" else run["result"][:220])
    elif typ == "turn.completed":
        run["usage"] = obj.get("usage") or {}
        run["complete"] = True
        emit(run, "system", "Ajan yanıtı alındı")
    elif typ in ("turn.failed", "error"):
        run["failed"] = True
        emit(run, "error", obj.get("message") or obj.get("error") or typ)
    elif typ not in ("item.updated", "turn.updated"):
        emit(run, "warn", "Tanımsız olay · " + str(typ))


async def execute(run, workspace=None):
    proc = None
    planner = run.get("lane") == "lead"
    prompt = ("You are a single read-only Fleet delegate. Do not delegate, use memory, "
              "change files, use network or read secrets. Inspect only project source files "
              "in current folder. Use short shell commands. Answer in Turkish in 2-4 short "
              "plain text bullets with filenames and findings, no markdown formatting. Task: " + run["task"])
    if planner:
        write = run.get("write")
        schema = "write-plan.json" if write else "plan.json"
        count = MAX_WRITERS if write else MAX_LANES
        scope = ("Implementation only. One distinct allowed file per worker, never add unrelated edits. "
                 "main.tsx: header, dialog, logs, replay. Fleet.tsx: cards/chart. style.css and "
                 "fleet.css: styling. server.py: API." if write else
                 "Read-only review only. Inspect relevant project sources, no changes.")
        prompt = (f"Plan only. No tools, delegation or memory. Choose the smallest sufficient set of "
                  f"1 to {count} independent tasks for AncalimonFleet. One for a focused job. "
                  "Use multiple only for distinct scopes. Return Turkish JSON. Short reason, roles "
                  "under 22 chars, self-contained tasks with filenames, exclusions and acceptance "
                  "criteria. Effort low for inventory, medium for routine, high for complex or "
                  "precision work. " + scope + " Goal: " + run["task"])
    if workspace:
        prompt = ("You are one authorized implementation delegate, NOT the orchestrator. "
                  "Actually edit ONLY " + run["file"] + " in this worktree. No other files, "
                  "no commits, delegation, memory, installs, network or secrets. Use apply_patch. "
                  "The parent handles Git, builds, browser tests and memory. Inspect only relevant "
                  "source. Preserve existing behavior. Report edits briefly in Turkish. Task: " + run["task"])
    try:
        cli = shutil.which("codex.exe") or shutil.which("codex")
        if not cli:
            raise RuntimeError("Codex CLI bulunamadı")
        proc = await asyncio.create_subprocess_exec(
            cli, "exec", "--skip-git-repo-check",
            *(["--approve-for-me"] if workspace else ["--sandbox", "read-only"]), "--ephemeral",
            "--color", "never", "--json", "-C", str(workspace or ROOT), "-m", run.get("model", MODEL),
            "-c", "model_reasoning_effort=" + run.get("effort", "medium"),
            *(["--output-schema", str(ROOT / schema)] if planner else []), "-", cwd=workspace or ROOT,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=8*1024*1024)
        proc.stdin.write(prompt.encode())
        await proc.stdin.drain()
        proc.stdin.close()
        async with asyncio.timeout(600):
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
        ok = code == 0 and run.get("complete") and run["result"] and not run.get("failed")
        if ok and planner:
            plan = json.loads(run["result"])
            validate(plan, run.get("write"))
            run["plan"] = plan
            run["result"] = plan["reason"]
        finish(run, ok, ("Plan hazır · " + run["result"] if planner else "Çalışma tamamlandı") if ok else f"Eksik veya hatalı CLI yanıtı · çıkış {code}. Codex oturumunu kontrol edin.")
    except (Exception, asyncio.CancelledError) as exc:
        if proc and proc.returncode is None:
            proc.kill()
            await proc.wait()
        finish(run, False, f"Çalışma kesildi · {type(exc).__name__} {exc}")


def new_lane(root, lane, role, task, effort="medium"):
    agent = dict(id=root["id"], lane=lane, role=role, task=task,
                 start=int(time.time()*1000), status="running" if lane == "lead" else "queued",
                 model=MODEL, effort=effort, commands=[], result="")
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
                if last is not None and not any(a["status"] == "error" for a in children):
                    await asyncio.sleep(max(0, 2 - (time.monotonic() - last)))
                if any(a["status"] == "error" for a in children):
                    finish(agent, False, "Önceki hata nedeniyle başlatılmadı")
                    return
                last = time.monotonic()
                agent["status"] = "running"
                emit(agent, "start", agent["model"] + " · " + agent["effort"])
            await execute(agent, job.folder / agent["lane"] if job else None)

    async with asyncio.TaskGroup() as group:
        for agent in children:
            group.create_task(worker(agent))


async def fleet(root):
    try:
        job = Integration(root, emit) if root.get("write") else None
        if job:
            job.log("stage", "Planlama · ana ajan")
        lead = new_lane(root, "lead", "Ana ajan", root["task"])
        lead["write"] = bool(job)
        await execute(lead)
        if lead["status"] != "done":
            finish(root, False, "Plan alınamadı. Alt ajanlar başlatılmadı.")
            return
        plan = lead["plan"]
        items = plan["lanes"]
        if job:
            await job.prepare(len(items))
            job.log("stage", f"Kodlama · {len(items)} ayrı Git çalışma alanı")
        children = []
        for i, item in enumerate(items, 1):
            a = new_lane(root, str(i), item["role"], item["task"], item["effort"])
            if job:
                a["file"] = item["file"]
                emit(a, "edit", "Dosya sorumluluğu · " + a["file"])
            children.append(a)
        await dispatch(children, job)
        ok = all(a["status"] == "done" for a in children)
        # Complete reports remain on the cards. Keep the coordinator summary bounded.
        root["result"] = "\n\n".join(
            a["role"] + "\n" + a["result"][:max(200, 4800 // len(children))]
            for a in children if a["status"] == "done")
        if ok and job:
            job.log("stage", "Fark kontrolü · dosya sahipliği")
            commits = [await job.collect(a, a["file"]) for a in children]
            await job.merge(commits)
        finish(root, ok, ("Birleştirme ve test tamamlandı" if job else f"{len(children)} rapor alındı") if ok else "En az bir ajan tamamlayamadı. Mevcut raporlar korundu.")
        if ok and job and root.get("auto_memory") and memory.eligible(root):
            enqueue(root)
    except (Exception, asyncio.CancelledError) as exc:
        for lane in root["lanes"]:
            if lane["status"] in ("running", "queued"):
                finish(lane, False, "Dağıtım kesildi")
        finish(root, False, f"Dağıtım kesildi · {type(exc).__name__} · {exc}")


class Task(BaseModel):
    task: str = Field(min_length=3, max_length=900)
    parallel: bool = False
    write: bool = False
    auto_memory: bool = True


@app.post("/runs")
async def start(payload: Task):
    global worker
    if worker and not worker.done():
        raise HTTPException(409)
    if len(payload.task.strip()) < 3 or (payload.write and not payload.parallel):
        raise HTTPException(422)
    run = dict(id=runs[0]["id"]+1 if runs else 1, task=clean(payload.task.strip()),
               status="running", start=int(time.time()*1000), events=[], commands=[], result="")
    runs.insert(0, run)
    del runs[20:]
    if payload.parallel:
        run["lanes"] = []
    run["write"] = payload.write
    run["auto_memory"] = payload.write and payload.auto_memory
    emit(run, "system", "codex exec · " + ("kod yazma" if payload.write else "salt okunur") + " · AncalimonFleet")
    worker = asyncio.create_task(fleet(run) if payload.parallel else execute(run))
    return {"id": run["id"]}


app.mount("/", StaticFiles(directory=ROOT / "dist", html=True))
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8741, access_log=False)
