"""Local HTTP contract and application lifecycle."""
import asyncio
import json
import secrets
import sqlite3
import time
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StrictBool

from Lab.Backend import launcher
from Lab.Backend.Brain import brain_view, memory
from Lab.Backend.Fleet.runtime import FleetRuntime, MODEL, MODELS, ROOT, ALLOWED, clean
from Lab.Backend.Storage import store
from Lab.Backend.Telemetry import collector as telemetry


class Confirmation(BaseModel):
    summary: str = Field(min_length=3, max_length=500)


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


class Lab(FleetRuntime):
    def __init__(self, state, host):
        super().__init__()
        self.STATE = state
        self.HOST = host
        self.key = secrets.token_urlsafe()
        self.telemetry_refresh_lock = asyncio.Lock()
        self.telemetry_refreshed = 0.0
        self.telemetry_unavailable = []

    @asynccontextmanager
    async def lifespan(self, application):
        self.db = store.connect(self.STATE)
        try:
            self.runs = store.recent(self.db)
            self.recover()
            await self.resume_publications()
            yield
        finally:
            pending = [task for task in [self.worker, *self.publications.values()] if task and not task.done()]
            for task in pending:
                task.cancel()
            await asyncio.gather(*pending, return_exceptions=True)
            self.db.close()
            self.db = None

    async def local(self, req: Request, call_next):
        if req.headers.get("host") != self.HOST or req.headers.get("origin", "http://"+self.HOST) != "http://"+self.HOST:
            return Response(status_code=403)
        if req.method != "GET" and req.headers.get("x-fleet") != self.key:
            return Response(status_code=403)
        res = await call_next(req)
        res.headers["X-Frame-Options"] = "DENY"
        res.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
        res.headers["Cache-Control"] = "no-store"
        return res

    async def history(self):
        return [dict(id=r["id"], task=r["task"], start=r["start"], end=r.get("end"), status=r["status"],
                     agents=[{k:a.get(k) for k in ("role","start","end","status")} for a in r.get("lanes", [r])])
                for (raw,) in self.db.execute("SELECT data FROM runs ORDER BY id DESC")
                for r in [json.loads(raw)]]

    def brain_catalog(self, req: Request):
        if req.headers.get("x-fleet") != self.key:
            raise HTTPException(403)
        try:
            return brain_view.BrainReader().catalog()
        except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
            raise HTTPException(503, "Brain verileri okunamadı. Yerel kasa ve runtime bağlantısını kontrol edin.")

    def brain_source(self, note_id: str, req: Request):
        if req.headers.get("x-fleet") != self.key:
            raise HTTPException(403)
        try:
            note = brain_view.BrainReader().detail(note_id)
        except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
            raise HTTPException(503, "Brain kaynağı okunamadı.")
        if note is None:
            raise HTTPException(404, "Kaynak bulunamadı.")
        return note

    async def memory_list(self):
        return [json.loads(raw) for raw, in self.db.execute("SELECT data FROM publications ORDER BY id DESC")]

    async def request_memory(self, run_id: int, confirmation: Confirmation | None = None):
        run = await self.historical_run(run_id)
        if memory.can_confirm(run):
            if not confirmation:
                raise HTTPException(422, "Doğrulanmış özet gerekli.")
            try:
                summary = memory.prose(confirmation.summary)
            except memory.Hold as exc:
                raise HTTPException(422, str(exc)) from exc
            previous = self.memory_state(run_id)
            if previous and previous.get("confirmed") != summary:
                raise HTTPException(409, "Farklı bir özet zaten kaydedilmiş.")
            self.enqueue(run, summary)
            return self.memory_state(run_id)
        if not memory.eligible(run):
            raise HTTPException(409, "Doğrulanmış bir birleşim gerekli.")
        self.enqueue(run)
        return self.memory_state(run_id)

    async def historical_run(self, run_id: int):
        row = self.db.execute("SELECT data FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(404)
        return self.controls(json.loads(row[0]))

    async def events(self):
        async def stream():
            seen = -1
            while True:
                if seen != self.revision:
                    seen = self.revision
                    snapshot = [self.controls(r) for r in json.loads(json.dumps(self.runs))]
                    data = json.dumps(dict(key=self.key, runs=snapshot, model=MODEL, models=MODELS, max_lanes=self.MAX_LANES, max_writers=self.MAX_WRITERS,
                                           memory=[m for r in self.runs if (m := self.memory_state(r["id"]))]))
                    yield f"id: {seen}\ndata: {data}\n\n"
                else:
                    yield ": ping\n\n"
                await asyncio.sleep(.35)
        return StreamingResponse(stream(), media_type="text/event-stream")

    def launcher_options(self):
        return dict(models=self.local_models(), files=sorted(ALLOWED),
                    workspaces={"lab":"Ancalimon AI Lab", "okx":"OkxWaveLab"})

    async def stop_agent(self, run_id: int, lane: str):
        root = next((r for r in self.runs if r["id"] == run_id), None)
        agent = self.run_agent(root, lane) if root else None
        proc = self.active_processes.get((run_id, lane))
        if not agent or agent["status"] != "running" or not proc or proc.returncode is not None:
            raise HTTPException(409, "Durdurulabilecek etkin panel süreci yok")
        if agent.get("cancelled"):
            raise HTTPException(409, "Durdurma zaten istendi")
        agent["cancelled"] = True
        self.emit(agent, "warn", "Kullanıcı ajanı durduruyor")
        try:
            await self.terminate_owned(proc)
        except (OSError, TimeoutError):
            agent["cancelled"] = False
            self.emit(agent, "warn", "Süreç sonlandırması doğrulanamadı")
            raise HTTPException(409, "Sonlandırma doğrulanamadı")
        return {"id": run_id, "lane": lane}

    async def resume_agent(self, run_id: int, lane: str):
        if self.worker and not self.worker.done():
            raise HTTPException(409, "Önce etkin görev tamamlanmalı")
        root = await self.historical_run(run_id)
        agent = self.run_agent(root, lane)
        if (not agent or root.get("write") or agent.get("supplied")
                or agent.get("status") not in ("done", "error")
                or not agent.get("persistent") or not agent.get("process_exited")
                or not telemetry.uid(agent.get("thread"))):
            raise HTTPException(409, "Bu oturum güvenli salt okunur devam için uygun değil")
        model, effort = agent.get("model"), agent.get("effort")
        try:
            self.validate_route(model, effort)
        except ValueError as exc:
            raise HTTPException(409, str(exc)) from exc
        actual = await asyncio.to_thread(telemetry.runtime, agent["thread"])
        if actual != (model, effort):
            raise HTTPException(409, "Oturum model ve eforu doğrulanamadı")
        # Await above may yield to another request. Recheck before reserving the worker.
        if self.worker and not self.worker.done():
            raise HTTPException(409, "Başka bir görev başladı")
        latest = self.runs[0]["id"] if self.runs else 0
        for (raw,) in self.db.execute("SELECT data FROM runs WHERE id > ?", (run_id,)):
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
        self.runs.insert(0, run)
        del self.runs[20:]
        self.emit(run, "system", "Codex oturumu UUID ile sürdürülüyor")
        self.worker = asyncio.create_task(self.execute(run))
        return {"id": run["id"]}

    async def start(self, payload: Task):
        if self.worker and not self.worker.done():
            raise HTTPException(409)
        managed = payload.mode != "fleet"
        if len(payload.task.strip()) < 3 or (not managed and payload.write and not payload.parallel):
            raise HTTPException(422)
        try:
            self.validate_route(payload.model, payload.effort)
            if managed:
                launcher.validate(payload, self.local_models())
            elif payload.workspace != "lab":
                raise ValueError("Fleet yalnız Lab projesinde çalışır")
            if payload.plan is not None:
                if not payload.parallel:
                    raise ValueError("Hazır plan için paralel çalışma gerekli")
                self.validate(payload.plan, payload.write, payload.model)
                # Redact user-supplied plan text before persistence or dispatch.
                for item in payload.plan["lanes"]:
                    for field in ("role", "task"):
                        item[field] = clean(item[field])
                payload.plan["reason"] = clean(payload.plan["reason"])
                self.validate(payload.plan, payload.write, payload.model)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        run = dict(model=payload.model, effort=payload.effort, mode=payload.mode,
                   id=self.runs[0]["id"]+1 if self.runs else 1, task=clean(payload.task.strip(), launcher.TEXT_LIMIT),
                   status="running", start=int(time.time()*1000), events=[], commands=[], result="")
        if managed:
            run.update(workspace=payload.workspace, save_summary=payload.save_summary, criteria=clean(payload.criteria, launcher.TEXT_LIMIT),
                       brain_read=payload.brain_read, file=payload.file if payload.write else "",
                       merge=payload.merge, verify_runtime=True)
        if payload.conductor is not None:
            run["verify_runtime"] = True
            run["conductor"] = str(payload.conductor)
        self.runs.insert(0, run)
        del self.runs[20:]
        use_lanes = (payload.mode == "orchestra" or payload.write) if managed else payload.parallel
        if use_lanes:
            run["lanes"] = []
        run["write"] = payload.write
        run["auto_memory"] = payload.write and payload.auto_memory
        label = payload.mode.title() if managed else "AncalimonFleet"
        self.emit(run, "system", "codex exec · " + ("kod yazma" if payload.write else "salt okunur") + " · " + label)
        self.worker = asyncio.create_task(self.fleet(run, payload.plan) if use_lanes else self.execute(run))
        return {"id": run["id"]}

    def refresh_live_telemetry(self):
        with sqlite3.connect(self.STATE / "fleet.db", timeout=5) as connection:
            return telemetry.refresh_registered(connection, telemetry.home())

    async def telemetry_summary(self):
        # Refresh registered sessions while the live view is open. Use a separate
        # connection so filesystem scanning never blocks the SSE event loop.
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_sessions'").fetchone():
            async with self.telemetry_refresh_lock:
                if time.monotonic() - self.telemetry_refreshed >= 5:
                    try:
                        self.telemetry_unavailable = await asyncio.to_thread(self.refresh_live_telemetry)
                    except (OSError, sqlite3.Error):
                        self.telemetry_unavailable = ["unavailable"]
                    self.telemetry_refreshed = time.monotonic()
        return {**telemetry.summary(self.db), "refresh_unavailable": len(self.telemetry_unavailable)}


def create_app(state=ROOT / ".runtime", host="127.0.0.1:8741"):
    lab = Lab(state, host)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lab.lifespan)
    app.state.lab = lab
    app.middleware('http')(lab.local)
    app.get('/history')(lab.history)
    app.get('/brain/catalog')(lab.brain_catalog)
    app.get('/brain/source/{note_id}')(lab.brain_source)
    app.get('/memory')(lab.memory_list)
    app.post('/memory/{run_id}')(lab.request_memory)
    app.get('/history/{run_id}')(lab.historical_run)
    app.get('/events')(lab.events)
    app.get('/launcher')(lab.launcher_options)
    app.post('/runs/{run_id}/agents/{lane}/stop')(lab.stop_agent)
    app.post('/runs/{run_id}/agents/{lane}/resume')(lab.resume_agent)
    app.post('/runs')(lab.start)
    app.get('/telemetry')(lab.telemetry_summary)
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True, check_dir=False))
    return app
