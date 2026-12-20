import asyncio
import json
import re
import secrets
import shutil
import sqlite3
import time
from pathlib import Path

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent
STATE = ROOT / ".runtime"
STATE.mkdir(exist_ok=True)
HOST = "127.0.0.1:8741"
MODEL = "gpt-6.2-sol"
key = secrets.token_urlsafe()
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
db = sqlite3.connect(STATE / "fleet.db")
db.execute("CREATE TABLE IF NOT EXISTS runs (id INTEGER PRIMARY KEY, data TEXT)")
runs = [json.loads(row[0]) for row in db.execute("SELECT data FROM runs ORDER BY id DESC LIMIT 20")]
revision = 1
worker = None


def clean(text):
    text = re.sub(r"(?i)(?:sk-[\w-]{12,}|gh[pousr]_\w+|bearer\s+\S+|(?:password|token|secret|api[_-]?key)\s*[:=]\s*\S+)", "[gizlendi]", str(text))
    return text[:6000]


def emit(run, kind, message):
    global revision
    now = int(time.time()*1000)
    run["events"].append([now, kind, clean(message)])
    run["events"] = run["events"][-120:]
    if run["status"] != "running":
        run["end"] = now
    with db:
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)", (run["id"], json.dumps(run)))
    revision += 1


def finish(run, ok, msg):
    run["status"] = "done" if ok else "error"
    emit(run, "done" if ok else "error", msg)


for previous in runs:
    if previous["status"] == "running":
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


@app.get("/events")
async def events():
    async def stream():
        seen = -1
        while True:
            if seen != revision:
                seen = revision
                data = json.dumps(dict(key=key, runs=runs, model=MODEL))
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
        elif item.get("type") == "agent_message" and typ == "item.completed":
            run["result"] = clean(item.get("text", ""))
            emit(run, "agent", run["result"][:220])
    elif typ == "turn.completed":
        run["usage"] = obj.get("usage") or {}
        run["complete"] = True
        emit(run, "system", "Ajan yanıtı alındı")
    elif typ in ("turn.failed", "error"):
        run["failed"] = True
        emit(run, "error", obj.get("message") or obj.get("error") or typ)
    elif typ not in ("item.updated", "turn.updated"):
        emit(run, "warn", "Tanımsız olay · " + str(typ))


async def execute(run):
    proc = None
    prompt = ("You are a single read-only Fleet delegate. Do not delegate, use memory, "
              "change files, use network or read secrets. Inspect only project source files "
              "in current folder. Use short shell commands. Answer in Turkish in 2-4 short "
              "plain text bullets with filenames and findings, no markdown formatting. Task: " + run["task"])
    try:
        cli = shutil.which("codex.exe") or shutil.which("codex")
        if not cli:
            raise RuntimeError("Codex CLI bulunamadı")
        proc = await asyncio.create_subprocess_exec(
            cli, "exec", "--skip-git-repo-check", "--sandbox", "read-only", "--ephemeral",
            "--color", "never", "--json", "-C", str(ROOT), "-m", MODEL,
            "-c", "model_reasoning_effort=medium", "-", cwd=ROOT,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=8*1024*1024)
        proc.stdin.write(prompt.encode())
        await proc.stdin.drain()
        proc.stdin.close()
        async with asyncio.timeout(600):
            async for line in proc.stdout:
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
        finish(run, ok, "Çalışma tamamlandı" if ok else f"Eksik veya hatalı CLI yanıtı · çıkış {code}. Codex oturumunu kontrol edin.")
    except (Exception, asyncio.CancelledError) as exc:
        if proc and proc.returncode is None:
            proc.kill()
            await proc.wait()
        finish(run, False, f"Çalışma kesildi · {type(exc).__name__} {exc}")


class Task(BaseModel):
    task: str = Field(min_length=3, max_length=900)


@app.post("/runs")
async def start(payload: Task):
    global worker
    if worker and not worker.done():
        raise HTTPException(409)
    if len(payload.task.strip()) < 3:
        raise HTTPException(422)
    run = dict(id=runs[0]["id"]+1 if runs else 1, task=clean(payload.task.strip()),
               status="running", start=int(time.time()*1000), events=[], commands=[], result="")
    runs.insert(0, run)
    del runs[20:]
    emit(run, "system", "codex exec · salt okunur · AvenoxFleet")
    worker = asyncio.create_task(execute(run))
    return {"id": run["id"]}


app.mount("/", StaticFiles(directory=ROOT / "dist", html=True))
if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8741, access_log=False)
