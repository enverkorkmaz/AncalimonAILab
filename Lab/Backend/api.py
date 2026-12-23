"""Loopback observation only. No executor, job recovery or publication queues."""
import asyncio
import json
import secrets
import os
import sqlite3
import time
from contextlib import asynccontextmanager, closing
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Response, Query
from fastapi.staticfiles import StaticFiles

from Lab.Backend.Brain import brain_view
from Lab.Backend.Storage import store
from Lab.Backend.Telemetry import collector as telemetry

ROOT = Path(__file__).resolve().parents[2]


class Lab:
    def __init__(self, state, host):
        self.STATE = state
        self.HOST = host
        self.key = secrets.token_urlsafe()
        self.telemetry_refresh_lock = asyncio.Lock()
        self.telemetry_refreshed = None
        self.telemetry_unavailable = []

    @asynccontextmanager
    async def lifespan(self, application):
        self.db = store.connect(self.STATE)
        try:
            yield
        finally:
            self.db.close()

    async def local(self, req: Request, call_next):
        if req.headers.get("host") != self.HOST or req.headers.get("origin", "http://"+self.HOST) != "http://"+self.HOST:
            return Response(status_code=403)
        if req.method != "GET":
            return Response(status_code=405)
        if req.url.path.split("/")[1] in {"history","brain","telemetry","memory","skills"} and req.headers.get("x-fleet") != self.key:
            return Response(status_code=403)
        res = await call_next(req)
        res.headers["X-Frame-Options"] = "DENY"
        res.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'"
        res.headers["Cache-Control"] = "no-store"
        return res

    async def history(self):
        return [dict(id=r["id"], task=f"Fleet #{r['id']}", start=r["start"], end=r.get("end"), status=r["status"],
                     agents=[{k:a.get(k) for k in ("role","start","end","status")} for a in r.get("lanes", [r])])
                for (raw,) in self.db.execute("SELECT data FROM runs ORDER BY id DESC")
                for r in [json.loads(raw)]]

    def brain_catalog(self, req: Request):
        try:
            return brain_view.BrainReader().catalog()
        except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
            raise HTTPException(503, "Brain verileri okunamadı. Yerel kasa ve runtime bağlantısını kontrol edin.")

    def brain_source(self, note_id: str, req: Request):
        try:
            note = brain_view.BrainReader().detail(note_id)
        except (brain_view.BrainUnavailable, OSError, ValueError, sqlite3.Error, ImportError, AttributeError):
            raise HTTPException(503, "Brain kaynağı okunamadı.")
        if note is None:
            raise HTTPException(404, "Kaynak bulunamadı.")
        return note

    async def memory_list(self):
        fields = ("id", "status", "merged", "saved", "receipt", "source", "sha", "event")
        return [{k: record[k] for k in fields if k in record}
                for raw, in self.db.execute("SELECT data FROM publications ORDER BY id DESC")
                for record in [json.loads(raw)]]

    async def historical_run(self, run_id: int):
        row = self.db.execute("SELECT data FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(404)
        run = json.loads(row[0])
        # Keep historical timing and lanes. Do not stream prompts or command output.
        return {"id": run_id, "events": [[e[0], e[1], e[3] if len(e)>3 else None]
                for e in run.get("events", []) if isinstance(e, list) and len(e)>=2],
                "tests": run.get("tests"), "decision": run.get("decision")}

    async def bootstrap(self):
        return {"key": self.key, "mode": "observer"}

    def skills(self, name: str = "ancalimon-orchestra"):
        directory = ROOT / "Skills"
        sources = {p.parent.name: p for p in directory.glob("*/SKILL.md")
                   if p.resolve().is_relative_to(directory.resolve())}
        if name not in sources:
            raise HTTPException(404)
        path = sources[name]
        installed = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") / "skills" / name
        return {"linked": installed.resolve() == path.parent.resolve(),
                "names": sorted(sources), "source": path.relative_to(ROOT).as_posix(),
                "body": path.read_text(encoding="utf-8")}

    def refresh_live_telemetry(self):
        with closing(sqlite3.connect(self.STATE / "fleet.db", timeout=5)) as connection:
            return telemetry.refresh_registered(connection, telemetry.home())

    async def economy(self, root: str | None = None, turn: int | None = Query(None, ge=1),
                      model: str | None = None, agent: str | None = None):
        from Lab.Backend.Telemetry.economy import report
        await self.refresh()
        def project():
            with closing(sqlite3.connect(self.STATE / "fleet.db")) as db:
                db.execute("BEGIN")
                return report(db, root, turn, model, agent)
        try:
            return await asyncio.to_thread(project)
        except ValueError:
            raise HTTPException(404)

    async def telemetry_summary(self, focus: str | None = None, project: str | None = None,
                                agent: str | None = None, page: int | None = Query(None, ge=1),
                                size: int = Query(100, ge=1, le=500)):
        await self.refresh()
        return {"brain_available": brain_view.CLI.is_file(), **telemetry.summary(self.db, focus=focus, project=project, agent_filter=agent, page=page, size=size), "refresh_unavailable": len(self.telemetry_unavailable)}

    async def refresh(self):
        # Refresh registered sessions while the live view is open. Use a separate
        # connection so filesystem scanning never blocks the SSE event loop.
        if self.db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_sessions'").fetchone():
            async with self.telemetry_refresh_lock:
                if self.telemetry_refreshed is None or time.monotonic() - self.telemetry_refreshed >= 5:
                    try:
                        self.telemetry_unavailable = await asyncio.to_thread(self.refresh_live_telemetry)
                    except (OSError, sqlite3.Error):
                        self.telemetry_unavailable = ["unavailable"]
                    self.telemetry_refreshed = time.monotonic()



def create_app(state=ROOT / ".runtime", host="127.0.0.1:8742"):
    lab = Lab(state, host)
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lab.lifespan)
    app.state.lab = lab
    app.middleware('http')(lab.local)
    app.get('/history')(lab.history)
    app.get('/brain/catalog')(lab.brain_catalog)
    app.get('/brain/source/{note_id}')(lab.brain_source)
    app.get('/memory')(lab.memory_list)
    app.get('/history/{run_id}')(lab.historical_run)
    app.get('/telemetry/economy')(lab.economy)
    app.get('/telemetry')(lab.telemetry_summary)
    app.get("/observer")(lab.bootstrap)
    app.get("/skills")(lab.skills)
    app.mount("/", StaticFiles(directory=ROOT / "dist", html=True, check_dir=False))
    return app
