"""Offline Fleet compatibility only. Never import from the observer."""
import asyncio
import json
import time
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel, Field, StrictBool

from Lab.Backend import launcher
from Lab.Backend.Fleet.runtime import FleetRuntime, MODEL, MODELS, ROOT, ALLOWED, clean
from Lab.Backend.Storage import store
from Lab.Backend.Telemetry import collector as telemetry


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


class LegacyFleet(FleetRuntime):
    async def history(self):
        return [dict(id=r["id"], task=r["task"], start=r["start"], end=r.get("end"), status=r["status"],
                     agents=[{k:a.get(k) for k in ("role","start","end","status")} for a in r.get("lanes", [r])])
                for (raw,) in self.db.execute("SELECT data FROM runs ORDER BY id DESC")
                for r in [json.loads(raw)]]

    async def historical_run(self, run_id: int):
        row = self.db.execute("SELECT data FROM runs WHERE id=?", (run_id,)).fetchone()
        if not row:
            raise HTTPException(404)
        return self.controls(json.loads(row[0]))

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
