"""One Fleet execution context per Lab application."""
import asyncio
import json
import os
import re
import shutil
import time

from Lab.Backend import launcher
from Lab.Backend.Brain import memory
from Lab.Backend.Fleet.integration import ROOT, ALLOWED, Integration, scopes, source_map, source_path
from Lab.Backend.Storage import store
from Lab.Backend.Telemetry import collector as telemetry

MODEL = "gpt-6.2-sol"
AUTO_EFFORTS = ("low", "medium", "high", "xhigh", "max")
MODELS = {
    "gpt-6.3-astra": AUTO_EFFORTS + ("ultra", "persistent"),
    MODEL: AUTO_EFFORTS + ("ultra",),
    "gpt-6-luna": AUTO_EFFORTS,
}

def limit(name, default):
    try:
        return max(1, min(20, int(os.getenv(name, default))))
    except ValueError:
        return default

MAX_LANES = limit("FLEET_MAX_LANES", 20)
MAX_WRITERS = min(len(ALLOWED), MAX_LANES)


def clean(text, size=6000):
    text = re.sub(r"(?i)(?:sk-[\w-]{12,}|gh[pousr]_\w+|bearer\s+\S+|(?:password|token|secret|api[_-]?key)\s*[:=]\s*\S+)", "[gizlendi]", str(text))
    return text[:size]


class FleetRuntime:
    MAX_LANES = MAX_LANES
    MAX_WRITERS = MAX_WRITERS
    Integration = Integration

    def __init__(self):
        self.db = None
        self.runs = []
        self.worker = None
        self.active_processes = {}
        self.publications = {}
        self.revision = 1

    def memory_state(self, run_id):
        return store.publication(self.db, run_id)

    def recover(self):
        for previous in self.runs:
            if previous["status"] == "running":
                for lane in previous.get("lanes", []):
                    if lane["status"] in ("running", "queued"):
                        self.finish(lane, False, "Bağlantı kesildi")
                self.finish(previous, False, "Servis yeniden başladı. Süreç sonucu bilinmiyor.")

    def validate_route(self, model, effort, *, automatic=False):
        if not isinstance(model, str) or effort not in MODELS.get(model, ()):
            raise ValueError("Geçersiz model veya akıl yürütme düzeyi")
        if automatic and effort not in AUTO_EFFORTS:
            raise ValueError("Bu düzey yalnızca açık seçimle kullanılabilir")

    def capacity(self):
        # Reserve a logical core and headroom for the browser, OS and build.
        available = 2
        if os.name == "nt":
            import ctypes
            stats = (ctypes.c_ulonglong * 8)()
            stats[0] = ctypes.sizeof(stats)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stats)):
                available = max(1, (stats[2] // (1024 ** 2) - 2048) // 1024)
        return max(1, min(limit("FLEET_CONCURRENCY", 6), (os.cpu_count() or 2)-1, available))

    def validate(self, plan, write, default_model=MODEL, *, automatic=False):
        if not isinstance(plan, dict) or set(plan) != {"reason", "lanes"}:
            raise ValueError("Geçersiz plan")
        items = plan.get("lanes")
        if not isinstance(items, list) or not 1 <= len(items) <= (self.MAX_WRITERS if write else self.MAX_LANES):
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
            self.validate_route(item.get("model", default_model), item.get("effort"), automatic=automatic)
            if write:
                check(item, "file", 48)
            tasks.add(task)
        if write:
            scopes(plan)

    def enqueue(self, run, confirmed=None):
        rid = run["id"]
        record = self.memory_state(rid) or {"id": rid, "status": "queued", "merged": run.get("merged")}
        if confirmed:
            record.setdefault("confirmed",confirmed)
        if record["status"] == "saved" or rid in self.publications:
            return

        def save():
            store.save_publication(self.db, record)
            self.revision += 1

        async def process():
            try:
                await memory.publish(run, record, save)
            finally:
                self.publications.pop(rid, None)

        record["status"] = "queued"
        save()
        self.publications[rid] = asyncio.create_task(process())

    async def resume_publications(self):
        for (raw,) in self.db.execute("SELECT data FROM runs").fetchall():
            run = json.loads(raw)
            state = self.memory_state(run["id"])
            if memory.eligible(run) or (state and state.get("confirmed") and memory.can_confirm(run)):
                if (state and state["status"] not in ("saved", "blocked")) or (not state and run.get("auto_memory")):
                    self.enqueue(run)

    def emit(self, run, kind, message):
        now = int(time.time()*1000)
        root = next(r for r in self.runs if r["id"] == run["id"])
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
        store.save_run(self.db, root, event)
        self.revision += 1

    def finish(self, run, ok, msg):
        run["status"] = "done" if ok else "error"
        self.emit(run, "done" if ok else "error", msg)

    def controls(self, root):
        for agent in root.get("lanes", [root]):
            proc = self.active_processes.get((root["id"], agent.get("lane", "fleet")))
            agent["can_stop"] = bool(proc and proc.returncode is None and not agent.get("cancelled"))
            agent["can_resume"] = bool(not root.get("write") and not agent.get("supplied")
                and agent.get("persistent") and agent.get("process_exited")
                and agent.get("thread") and agent["status"] in ("done", "error"))
        return root

    def ingest(self, run, obj):
        typ = obj.get("type")
        if typ == "thread.started":
            run["thread"] = obj.get("thread_id")
            if run.get("resume_from") and run["thread"] != run["resume_from"]:
                run["failed"] = True
            self.emit(run, "system", "Codex oturumu açıldı")
        elif typ == "turn.started":
            self.emit(run, "agent", "Ajan görevi aldı")
        elif typ in ("item.started", "item.completed"):
            item = obj.get("item", {})
            if item.get("type") == "command_execution":
                cmd = item.get("command", "")
                if typ == "item.started":
                    self.emit(run, "tool", cmd)
                else:
                    code = item.get("exit_code")
                    run["commands"].append(dict(command=clean(cmd), code=code))
                    self.emit(run, "tool" if code == 0 else "warn", f"Komut sona erdi · çıkış {code}")
                    if code != 0:
                        output = str(item.get("aggregated_output") or "").casefold()
                        if any(marker in output for marker in (
                            "helper_unknown_error", "setup refresh had errors",
                            "windows sandbox failed", "codex-windows-sandbox-setup",
                        )):
                            run["failed"] = True
                            run["failure_kind"] = "windows_sandbox"
                            self.emit(run, "error", "Windows sandbox başlatılamadı. Dizin izinlerini ve Codex sandbox kaydını denetleyin.")
            elif item.get("type") == "file_change":
                for change in item.get("changes", []):
                    self.emit(run, "edit", f"{change.get('kind')} · {change.get('path')}")
            elif item.get("type") == "agent_message" and typ == "item.completed":
                message = item.get("text", "")
                if run.get("mode") in ("direct", "orchestra"):
                    run["result"] = clean(message, launcher.TEXT_LIMIT)
                elif run.get("lane") == "lead":
                    run["result"] = clean(message, 40000)
                else:
                    run["result"] = clean(message)
                planning = run.get("lane") == "lead" and run.get("mode") != "orchestra"
                self.emit(run, "agent", "İş bölümü hazırlanıyor" if planning else run["result"][:220])
        elif typ == "turn.completed":
            run["usage"] = obj.get("usage") or {}
            run["complete"] = True
            self.emit(run, "system", "Ajan yanıtı alındı")
        elif typ in ("turn.failed", "error"):
            run["failed"] = True
            self.emit(run, "error", obj.get("message") or obj.get("error") or typ)
        elif typ not in ("item.updated", "turn.updated"):
            self.emit(run, "warn", "Tanımsız olay · " + str(typ))

    def fleet_prompt(self, run, workspace, planner):
        prompt = ("You are a single read-only Fleet delegate. Do not delegate, use memory, "
                  "change files, use network or read secrets. Inspect only project source files "
                  "in current folder. Use short shell commands. Answer in Turkish in 2-4 short "
                  "plain text bullets with filenames and findings, no markdown formatting. Task: " + run["task"])
        if planner:
            write = run.get("write")
            count = self.MAX_WRITERS if write else self.MAX_LANES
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

    def local_models(self):
        return launcher.catalog(telemetry.home().parent / "models_cache.json", MODELS)

    async def execute(self, run, workspace=None, *, assessment=None):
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
                              for k, levels in self.local_models().items() if set(levels).intersection(AUTO_EFFORTS)}
                prompt = assessment or launcher.prompt(run, folder, routes, self.MAX_LANES)
                sandbox = ["--sandbox", "workspace-write" if workspace else "read-only"]
            else:
                folder = workspace or ROOT
                prompt = self.fleet_prompt(run, workspace, planner)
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
            self.active_processes[process_key] = proc
            run["persistent"] = True
            self.emit(run, "system", "Yönetilen Codex süreci başladı")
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
                        self.emit(run, "warn", "Geçersiz JSONL satırı")
                        continue
                    self.ingest(run, event)
                code = await proc.wait()
            run["process_exited"] = True
            if run.get("cancelled"):
                self.finish(run, False, "Ajan kullanıcı tarafından durduruldu.")
                return
            ok = code == 0 and run.get("complete") and run["result"] and not run.get("failed")
            if run.get("failure_kind") == "windows_sandbox":
                self.finish(run, False, "Windows sandbox hatası · komut çalıştırılamadı.")
                return
            if run.get("verify_runtime"):
                actual = await asyncio.to_thread(telemetry.runtime, run.get("thread"))
                run["verified"] = actual == (run["model"], run["effort"])
                if actual and not run["verified"]:
                    run["observed_model"], run["observed_effort"] = actual
                if not run["verified"]:
                    self.finish(run, False, "Model veya efor kaydı eksik ya da istekle uyuşmuyor.")
                    return
            if ok and lead:
                plan = json.loads(run["result"]) if planner else launcher.optional_plan(run["result"])
                if planner or plan is not None:
                    self.validate(plan, run.get("write"), run.get("model", MODEL), automatic=True)
                    if managed:
                        for item in plan["lanes"]:
                            launcher.check_route(routes, item.get("model"), item["effort"])
                    run["plan"] = plan
                    run["result"] = plan["reason"]
            self.finish(run, ok, ("Plan hazır · " + run["result"] if lead and "plan" in run else "Çalışma tamamlandı") if ok else f"Eksik veya hatalı CLI yanıtı · çıkış {code}. Codex oturumunu kontrol edin.")
        except (Exception, asyncio.CancelledError) as exc:
            if proc and proc.returncode is None:
                try:
                    await self.terminate_owned(proc)
                except (OSError, TimeoutError):
                    self.emit(run, "warn", "Süreç sonlandırması doğrulanamadı")
            if proc and proc.returncode is not None:
                run["process_exited"] = True
            self.finish(run, False, "Ajan kullanıcı tarafından durduruldu." if run.get("cancelled")
                   else f"Çalışma kesildi · {type(exc).__name__} {exc}")
        finally:
            self.active_processes.pop(process_key, None)

    async def terminate_owned(self, proc):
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

    def run_agent(self, root, lane):
        return next((a for a in root.get("lanes", [root])
                     if a.get("lane", "fleet") == lane), None)

    def new_lane(self, root, lane, role, task, effort="medium", model=MODEL):
        agent = dict(id=root["id"], lane=lane, role=role, task=task,
                     start=int(time.time()*1000), status="running" if lane == "lead" else "queued",
                     model=model, effort=effort, commands=[], result="")
        agent["verify_runtime"] = root.get("verify_runtime", False)
        if root.get("mode") in ("direct", "orchestra"):
            agent.update(mode=root["mode"], workspace=root["workspace"],
                         criteria=root["criteria"], brain_read=root["brain_read"], write=root["write"])
        root["lanes"].append(agent)
        self.emit(agent, "assign", f"{role} · {task}")
        return agent

    async def dispatch(self, children, job):
        slots = asyncio.Semaphore(self.capacity())
        start_lock = asyncio.Lock()
        last = None

        async def worker(agent):
            nonlocal last
            async with slots:
                async with start_lock:
                    if last is not None and not any(a["status"] == "error" and not a.get("cancelled") for a in children):
                        await asyncio.sleep(max(0, 2 - (time.monotonic() - last)))
                    if any(a["status"] == "error" and not a.get("cancelled") for a in children):
                        self.finish(agent, False, "Önceki hata nedeniyle başlatılmadı")
                        return
                    last = time.monotonic()
                    agent["start"] = int(time.time()*1000)
                    agent["status"] = "running"
                    self.emit(agent, "start", agent["model"] + " · " + agent["effort"])
                await self.execute(agent, job.folder / agent["lane"] if job else None)

        async with asyncio.TaskGroup() as group:
            for agent in children:
                group.create_task(worker(agent))

    async def fleet_lead(self, root, supplied, model):
        role = "Orchestra" if root.get("mode") == "orchestra" else "Hazır plan" if supplied else "Ana ajan"
        lead = self.new_lane(root, "lead", role, root["task"], root.get("effort", "medium"), model)
        lead["write"] = root.get("write", False)
        if supplied is None:
            await self.execute(lead)
        else:
            # Keep the plan record for replay and verified publication without launching a lead.
            lead.update(supplied=True, plan=supplied, result=supplied["reason"])
            self.finish(lead, True, "Hazır plan · " + supplied["reason"])
        if lead["status"] != "done":
            self.finish(root, False, "Plan alınamadı. Alt ajanlar başlatılmadı.")
        elif "plan" not in lead and root.get("mode") == "orchestra":
            root["result"] = lead["result"]
            self.finish(root, True, "Orchestra görevi tamamladı")
        else:
            return lead["plan"]["lanes"]

    async def assess(self, root, children):
        """Resume the verified planner once after successful independent work."""
        lead = root["lanes"][0]
        prompt = launcher.assessment(children)
        for key in ("end","complete","process_exited","verified","usage"):
            lead.pop(key, None)
        lead.update(status="running", result="", resume_from=lead["thread"])
        self.emit(lead,"stage","Conductor · kabul kriterleri denetleniyor")
        await self.execute(lead, assessment=prompt)
        if lead["status"] != "done":
            return False
        verdict = json.loads(lead["result"])
        if (not isinstance(verdict,dict) or verdict.get("decision") not in ("accepted","rejected")
                or not isinstance(verdict.get("summary"),str) or not verdict["summary"].strip()):
            raise ValueError("Conductor kabul yanıtı geçersiz")
        root["decision"] = verdict["decision"]
        root["result"] = lead["result"] = clean(verdict["summary"],launcher.TEXT_LIMIT)
        return root["decision"]=="accepted"

    async def fleet(self, root, supplied=None):
        try:
            job = self.Integration(root, self.emit) if root.get("write") else None
            model = root.get("model", MODEL)
            single_write = job is not None and root.get("mode") in ("direct", "orchestra")
            if single_write:
                items = [dict(role=root["mode"].title(), task=root["task"], file=root["file"],
                              model=model, effort=root["effort"])]
            else:
                if job:
                    job.log("stage", "Hazır plan" if supplied else "Planlama · ana ajan")
                items = await self.fleet_lead(root, supplied, model)
                if items is None:
                    return
            if job:
                await job.prepare(len(items))
                job.log("stage", f"Kodlama · {len(items)} ayrı Git çalışma alanı")
            children = []
            for i, item in enumerate(items, 1):
                a = self.new_lane(root, str(i), item["role"], item["task"], item["effort"],
                             item.get("model", model))
                if job:
                    a["file"] = item["file"]
                    self.emit(a, "edit", "Dosya sorumluluğu · " + a["file"])
                children.append(a)
            await self.dispatch(children, job)
            ok = all(a["status"] == "done" for a in children)
            if ok and root.get("mode")=="orchestra" and not job:
                ok = await self.assess(root, children)
                self.finish(root, ok, "Conductor sonuçları kabul etti" if ok else "Kabul doğrulanamadı. Ajan raporları korundu.")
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
            self.finish(root, ok, summary if ok else "En az bir ajan tamamlayamadı. Mevcut raporlar korundu.")
            if ok and job and root.get("auto_memory") and memory.eligible(root):
                self.enqueue(root)
        except (Exception, asyncio.CancelledError) as exc:
            if root.get("write") and root.get("candidate") and root.get("tests") == "failed":
                root["decision"] = "rejected"
            for lane in root["lanes"]:
                if lane["status"] in ("running", "queued"):
                    self.finish(lane, False, "Dağıtım kesildi")
            self.finish(root, False, f"Dağıtım kesildi · {type(exc).__name__} · {exc}")
