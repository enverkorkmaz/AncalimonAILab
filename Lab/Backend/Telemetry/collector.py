"""Local, opt-in Codex rollout counters and Fleet projections. No network or AI."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import time
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

from Lab.Backend.Telemetry.reconcile import reconcile

DB = Path(__file__).resolve().parents[3] / ".runtime/fleet.db"
FIELDS = {
    "input": "input_tokens",
    "cached": "cached_input_tokens",
    "output": "output_tokens",
    "reasoning": "reasoning_output_tokens",
    "total": "total_tokens",
}
WINDOWS = {300: "five_hour", 10080: "weekly"}
EFFORTS = (
    "none",
    "minimal",
    "low",
    "medium",
    "high",
    "xhigh",
    "max",
    "ultra",
    "persistent",
)


def obj(x):
    return x if isinstance(x, dict) else {}


def uid(x):
    try:
        return str(UUID(str(x)))
    except ValueError:
        return None


def number(x):
    return x if type(x) is int and 0 <= x < 2**63 else None


def model(x):
    return (
        x
        if isinstance(x, str) and re.fullmatch(r"gpt-[0-9][a-z0-9.-]{0,48}", x)
        else None
    )


def usage(raw):
    result = {k: number(obj(raw).get(v)) for k, v in FIELDS.items()}
    if result["total"] is None and None not in (result["input"], result["output"]):
        result["total"] = result["input"] + result["output"]
        result["derived"] = True
    return result


def stamp(x):
    try:
        dt = datetime.fromisoformat(x)
        if dt.tzinfo:
            return dt.timestamp()
    except (TypeError, ValueError, OSError, OverflowError):
        pass


def quota(record, now):
    out = dict.fromkeys(WINDOWS.values())
    at = record.get("at")
    if at is not None:
        for name in out:
            w = record.get(name)
            if w:
                reset = w["reset"]
                out[name] = dict(
                    w,
                    at=at,
                    source="Codex JSONL",
                    stale=not 0 <= now - at <= 2700
                    or (reset is not None and reset <= now),
                )
    return out


def observe(s, event):
    p = obj(event.get("payload"))
    at = stamp(event.get("timestamp"))
    if at is None:
        return
    ms = int(at * 1000)
    kind = event.get("type")
    if kind == "session_meta":
        s.setdefault("start", ms)
        return
    if kind == "turn_context":
        if ms < s.get("started", 0) or (s.get("turn") and uid(p.get("turn_id")) != s["turn"]):
            return
        s["context_at"] = ms
        s["current"] = [
            model(p.get("model")),
            p.get("effort") if p.get("effort") in EFFORTS else None,
        ]
        return
    if kind != "event_msg":
        return
    typ = p.get("type")
    if typ in (
        "task_started",
        "task_complete",
        "turn_aborted",
        "task_failed",
    ) and ms >= s.get("last", 0):
        if typ == "task_started" and ms > s.get("last", 0):
            s["started"] = ms
            s["turn"] = uid(p.get("turn_id"))
            if s.get("context_at", -1) < ms or s["turn"]:
                s.pop("current", None)
            for k in ("tests", "decision", "outcome", "failure", "changed"):
                s.pop(k, None)
        item = [ms, typ]
        if not s.get("timeline") or s["timeline"][-1] != item:
            s["timeline"] = (s.get("timeline", []) + [item])[-80:]
        s["last"] = ms
        s["status"] = {"task_started": "running", "task_complete": "done"}.get(
            typ, "error"
        )
        s["end"] = None if typ == "task_started" else ms
    if typ != "token_count":
        return
    limits = obj(p.get("rate_limits"))
    if (
        isinstance(p.get("rate_limits"), dict)
        and limits.get("limit_id") in (None, "codex")
        and at >= s.get("quota", {}).get("at", 0)
    ):
        q = s["quota"] = {"at": at}
        for slot in ("primary", "secondary"):
            w = obj(limits.get(slot))
            name = WINDOWS.get(number(w.get("window_minutes")))
            used = w.get("used_percent")
            if name and type(used) in (int, float) and 0 <= used <= 100:
                q[name] = {"remaining": 100 - used, "reset": number(w.get("resets_at"))}
    raw = obj(obj(p.get("info")).get("total_token_usage"))
    if not raw or at < s.get("measured", 0):
        return
    # Absolute counters. A duplicate or resume observation never adds a second copy.
    values = usage(raw)
    if values["total"] is None and (s.get("usage", {}).get("total") is not None or all(values[k] is None for k in FIELDS)):
        return
    if values != s.get("usage"):
        pair = s.get("current", [None, None])
        if pair not in s.setdefault("pairs", []):
            s["pairs"].append(pair)
    s.update(usage=values, measured=at)


def header(path):
    with path.open("rb") as f:
        event = obj(json.loads(f.readline()))
    if event.get("type") != "session_meta":
        return None, None
    p = obj(event.get("payload"))
    spawn = obj(obj(obj(p.get("source")).get("subagent")).get("thread_spawn"))
    return uid(p.get("id")), uid(spawn.get("parent_thread_id"))


def home():
    return Path(os.getenv("CODEX_HOME") or Path.home() / ".codex") / "sessions"


def candidates(directory, ids):
    for ident in ids:
        value = UUID(ident)
        if value.version == 7:
            try:
                day = datetime.fromtimestamp((value.int >> 80) / 1000)
            except (ValueError, OverflowError, OSError):
                continue
            for delta in (-1, 0, 1):
                date = (day + timedelta(days=delta)).strftime("%Y/%m/%d")
                yield from (directory / date).glob(f"rollout-*-{ident}.jsonl")
        else:
            yield from directory.glob(f"*/*/*/rollout-*-{ident}.jsonl")


def runtime(thread, directory=None):
    """Use the same rollout selection and turn rules as the collector."""
    db = sqlite3.connect(":memory:")
    try:
        sync(db, directory or home(), thread, None)
        state = json.loads(db.execute("SELECT data FROM orchestra_sessions WHERE id=?",
                                      (uid(thread),)).fetchone()[0])
        if state.get("current"):
            return tuple(state["current"])
    except (ValueError, OSError, RecursionError):
        return None
    finally:
        db.close()


def continuation(paths):
    # Multiple copies are unambiguous only if one extends all the others.
    longest = max(paths, key=lambda path: (path.stat().st_size, str(path)))
    for path in paths:
        if path == longest:
            continue
        with path.open("rb") as before, longest.open("rb") as after:
            while chunk := before.read(65536):
                if after.read(len(chunk)) != chunk:
                    raise ValueError("Conflicting rollouts for UUID")
    return longest


def sync(db, directory, root, project, children=(), discover=False):
    """Discover by metadata only. Read events solely for explicitly scoped threads."""
    if not uid(root) or not re.fullmatch("[a-zA-Z0-9_-]{1,48}", project or "Lab"):
        raise ValueError("Invalid thread or project code")
    root = uid(root)
    links = {root: None}
    for child in children:
        if not uid(child) or uid(child) == root:
            raise ValueError("Invalid child")
        links[uid(child)] = root
    db.execute(
        "CREATE TABLE IF NOT EXISTS orchestra_sessions(id TEXT PRIMARY KEY, root TEXT, data TEXT)"
    )
    from . import economy
    db.execute("CREATE TABLE IF NOT EXISTS context_economy(id TEXT PRIMARY KEY, metrics TEXT NOT NULL)")
    previous = {
        i: json.loads(raw)
        for i, raw in db.execute(
            "SELECT id,data FROM orchestra_sessions WHERE root=?", (root,)
        )
    }
    for i, state in previous.items():
        links.setdefault(i, state["parent"])
    project = project or previous.get(root, {}).get("project", "Lab")
    found, copies = {}, {}
    paths = (
        directory.glob("*/*/*/rollout-*.jsonl")
        if discover
        else candidates(directory, links)
    )
    for path in paths:
        # UUIDv7 child sessions start after their parent. Skip earlier unrelated files.
        ident = uid(path.stem[-36:])
        if not ident or (
            ident not in links and ident < root and UUID(root).version == 7
        ):
            continue
        try:
            if path.is_symlink() or not path.resolve().is_relative_to(
                directory.resolve()
            ):
                continue
            sid, parent = header(path)
            if sid == ident:
                copies.setdefault(sid, []).append(path)
                found[sid] = (path, parent)
        except (ValueError, OSError, RecursionError):
            continue
    if root not in found or any(uid(c) not in found for c in children):
        raise ValueError("Session unavailable")
    while True:
        more = {
            i: parent
            for i, (_, parent) in found.items()
            if parent in links and i not in links
        }
        if not more:
            break
        links.update(more)
    changes = []
    for i, parent in links.items():
        if i not in found:
            raise ValueError("Registered session unavailable")
        path, actual = found[i]
        if len(copies[i]) > 1:
            path = continuation(copies[i])
        if i != root and actual and actual not in links:
            raise ValueError("Unrelated thread")
        old = previous.get(i, {})
        stat = path.stat()
        fingerprint = [stat.st_ino, stat.st_size, stat.st_mtime_ns]
        if (old.get("format") == 3 and old.get("fingerprint") == fingerprint and old.get("project") == project
                and old.get("parent") == (actual or parent)):
            continue
        pos = old.get("offset", 0) if old.get("format") == 3 else 0
        with path.open("rb") as f:
            if pos and f.seek(0, 2) >= pos:
                f.seek(max(0, pos - 128))
                if hashlib.sha256(f.read(min(128, pos))).hexdigest() != old.get(
                    "anchor"
                ):
                    pos = 0
            else:
                pos = 0
            cache = db.execute("SELECT metrics FROM context_economy WHERE id=?", (i,)).fetchone()
            if not cache:
                pos = 0
            metrics = json.loads(cache[0]) if pos else {}
            rebuilding = not pos
            s = json.loads(json.dumps(old)) if pos else {}
            if not pos:
                for k in (*REPORT, "orchestra"):
                    if k in old:
                        s[k] = old[k]
            s.update(format=3, fingerprint=fingerprint, parent=(actual or parent) if i != root else actual, project=project,
                     parent_source="session_meta" if actual else "conductor" if parent else None)
            f.seek(pos)
            for line in f:
                if not line.endswith(b"\n"):
                    break
                try:
                    event = obj(json.loads(line))
                    observe(s, event)
                    economy.consume(metrics, s, event, i)
                except (ValueError, RecursionError):
                    s["malformed"] = s.get("malformed", 0) + 1
                pos += len(line)
            f.seek(max(0, pos - 128))
            s.update(
                offset=pos, anchor=hashlib.sha256(f.read(min(128, pos))).hexdigest()
            )
            if rebuilding and old and s.get("last") == old.get("last"):
                for k in REPORT:
                    if k in old:
                        s[k] = old[k]
            if s != old:
                changes.append(
                    (i, root, json.dumps(s), json.dumps(old) if old else None, json.dumps(metrics))
                )
    with db:
        for i, group, raw, before, metrics in changes:
            if before is None:
                db.execute(
                    "INSERT INTO orchestra_sessions VALUES(?,?,?)", (i, group, raw)
                )
            elif not db.execute(
                "UPDATE orchestra_sessions SET data=? WHERE id=? AND root=? "
                "AND json(data)=json(?)",
                (raw, i, group, before),
            ).rowcount:
                raise ValueError("Concurrent sync, refresh again")
            db.execute("INSERT OR REPLACE INTO context_economy VALUES(?,?)", (i, metrics))


def refresh_registered(db, directory):
    """Refresh only previously registered Orchestra groups, without scanning unrelated headers."""
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_sessions'").fetchone():
        return []
    roots = [r[0] for r in db.execute(
        "SELECT DISTINCT root FROM orchestra_sessions"
    )]
    unavailable = []
    for root in roots:
        try:
            sync(db, directory, root, None)
        except (OSError, ValueError, sqlite3.Error):
            unavailable.append(root)
    return unavailable


def agent(row):
    a = {
        k: row.get(k)
        for k in (
            "lane",
            "start",
            "end",
            "status",
            "retries",
            "files",
            "added",
            "deleted",
        )
    }
    a.update(
        model=model(row.get("model")),
        effort=row.get("effort") if row.get("effort") in EFFORTS else None,
    )
    a["verified"] = row.get("verified")
    if a["verified"] is False:
        a["model"] = model(row.get("observed_model"))
        a["effort"] = (
            row.get("observed_effort")
            if row.get("observed_effort") in EFFORTS
            else None
        )
    a.update(usage(row.get("usage")))
    return a


def summary(db, now=None, focus=None, *, page=None, size=100, project=None,
            agent_filter=None, since=None, until=None):
    now = time.time() if now is None else now
    result, groups, newest = [], {}, {}
    tables = {
        x[0] for x in db.execute("SELECT name FROM sqlite_master WHERE type='table'")
    }
    if "orchestra_sessions" in tables:
        for i, group, raw in db.execute("SELECT * FROM orchestra_sessions"):
            s = json.loads(raw)
            q = s.get("quota", {})
            if q.get("at", 0) > newest.get("at", 0):
                newest = q
            pairs = list(s.get("pairs", []))
            if "current" in s or not pairs:
                pairs.append(s.get("current", [None, None]))
            m, effort = [p[0] if len(set(p)) == 1 else None for p in zip(*pairs)]
            a = agent(
                dict(
                    s,
                    lane="conductor" if i == group else i[:13],
                    model=m,
                    effort=effort,
                )
            )
            a.update(s.get("usage", {}))
            a["verified"] = True if m and effort else None
            a.update(source="registered_cli", usage_source="codex_jsonl", usage_kind="absolute",
                     timeline=s.get("timeline", []), parent_source=s.get("parent_source"),
                     reported={k: s[k] for k in REPORT if k in s},
                     model_evidence="mixed" if len({p[0] for p in pairs if p[0]}) > 1
                     else "observed" if m else "unknown")
            for field in ("tests", "decision", "outcome"):
                a[field] = s.get(field)
            a.update(
                thread=i,
                parent=s["parent"],
                measured=s.get("measured"),
                malformed=s.get("malformed", 0),
            )
            a["status"] = s.get("outcome") or s.get("status", "unknown")
            if (
                a["status"] == "running"
                and now - max(s.get("last", 0) / 1000, s.get("measured", 0)) > 2700
            ):
                a["status"] = "unknown"
            r = groups.setdefault(
                group, {"id": group, "project": s["project"], "agents": [],
                        "start": None, "end": None, "status": "unknown",
                        "source": "registered_cli", "mode": None,
                        "orchestra_evidence": None}
            )
            r["agents"].append(a)
            if i == group:
                r.update(
                    orchestra_evidence="reported" if s.get("orchestra") else None,
                    start=a["start"],
                    end=a["end"],
                    status=a["status"],
                    tests=s.get("tests"),
                    decision=s.get("decision"),
                )
    result.extend(groups.values())
    if "runs" in tables:
        query = (
            "SELECT json_remove(data,'$.events','$.result','$.task','$.commands') "
            "FROM runs ORDER BY id DESC"
        )
        for (raw,) in db.execute(query):
            r = json.loads(raw)
            lead = next((uid(a.get("thread")) for a in r.get("lanes", [])
                         if a.get("lane") == "lead" and not a.get("supplied")), None)
            agents = [
                dict(
                    agent(a),
                    lane=a.get("lane", "single"),
                    thread=uid(a.get("thread")),
                    source="fleet", usage_source="fleet", usage_kind="turn", parent_source="fleet",
                    measured=a.get("measured"),
                    model_evidence="observed" if a.get("verified") is True or
                    a.get("observed_model") else "requested",
                    parent=(lead if lead and a.get("lane") != "lead" else uid(r.get("conductor"))),
                )
                for a in r.get("lanes", [r])
                if not a.get("supplied")
            ]
            for item in agents:
                if item["status"] in ("running", "queued"):
                    item["status"] = "unknown"
            result.append(
                {
                    "id": str(r["id"]),
                    "mode": r.get("mode"),
                    "source": "fleet",
                    "orchestra_evidence": r.get("orchestra_evidence")
                    if r.get("orchestra_evidence") in ("verified", "requested")
                    else "requested" if r.get("mode") == "orchestra" else None,
                    "project": "OkxWaveLab" if r.get("workspace")=="okx" else "Ancalimon AI Lab",
                    "status": "unknown" if r["status"] in ("running","queued") else r["status"],
                    "start": r.get("start"),
                    "end": r.get("end"),
                    "agents": agents,
                    "conductor": r.get("conductor"),
                    "tests": r.get("tests"),
                    "decision": "accepted" if r.get("merged") else r.get("decision"),
                }
            )
    result.sort(key=lambda r: (r["start"] or 0, str(r["id"])), reverse=True)
    selected = []
    for r in result:
        if focus and str(focus) not in (r["id"], r.get("conductor")):
            continue
        if project and project.casefold() != r["project"].casefold():
            continue
        if since is not None and (r["start"] is None or r["start"] < since):
            continue
        if until is not None and (r["start"] is None or r["start"] > until):
            continue
        selected.append(r)
    reconcile(result, selected, FIELDS)
    if agent_filter:
        for r in selected:
            r["agents"] = [a for a in r["agents"] if any(
                agent_filter.casefold() in str(a.get(k) or "").casefold()
                for k in ("lane", "thread", "model", "effort", "status", "source"))]
        selected = [r for r in selected if r["agents"]]
    data = {"quota": quota(newest, now), "runs": selected}
    if page is None:
        return data
    if type(page) is not int or page < 1 or type(size) is not int or size < 1:
        raise ValueError("Invalid page or size")
    totals = compact(data)
    totals["runs"] = len(selected)
    all_agents = [a for r in selected for a in r["agents"]]
    totals["sessions"] = len(all_agents)
    totals["tokens"] = {k: sum(a[k] for a in all_agents) if all_agents and
                        all(a[k] is not None for a in all_agents) else None for k in FIELDS}
    data.update(page=page, size=size, total=len(selected), totals=totals,
                runs=selected[(page - 1) * size:page * size])
    return data


def compact(data):
    agents = [a for r in data["runs"] for a in r["agents"]]
    totals = {}
    for a in agents:
        name = a["model"] or "unknown"
        if a["total"] is not None:
            totals[name] = totals.get(name, 0) + a["total"]
    return {
        "quota": data["quota"],
        "known_tokens": totals,
        "tasks": {
            k: sum(r["status"] == k for r in data["runs"])
            for k in ("running", "done", "error", "unknown")
        },
        "missing": sum(a["total"] is None for a in agents),
        "agents": {
            k: sum(a["status"] == k for a in agents)
            for k in ("running", "done", "error", "unknown", "queued")
        },
    }


REPORT = ("role", "brief", "delegation", "selection", "parallel", "depends",
          "ownership", "failure", "changed", "tests", "decision", "outcome", "retries")


def report(args):
    marks = {k: v for k, v in vars(args).items() if k in REPORT and v is not None}
    if args.orchestra:
        marks["orchestra"] = True
    if number(marks.get("retries", 0)) is None:
        raise ValueError("Invalid retries")
    for value in marks.values():
        if isinstance(value, str) and (not 0 < len(value.strip()) <= 180
                or not value.isprintable() or re.search(r"(?i)sk-|bearer |password|api.key|://|[A-Z]:[\\/]", value)):
            raise ValueError("Use a brief non-sensitive label or relative path")
    return marks


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--session", default=os.getenv("CODEX_THREAD_ID"))
    parser.add_argument("--project")
    parser.add_argument("--child", action="append", default=[])
    parser.add_argument("--expect", nargs=2, metavar=("MODEL", "EFFORT"))
    parser.add_argument(
        "--discover", action="store_true", help="also discover nested rollout headers"
    )
    parser.add_argument("--history", action="store_true")
    parser.add_argument("--detail", action="store_true")
    parser.add_argument("--mark", help="thread UUID for manual verification")
    parser.add_argument("--tests", choices=["passed", "failed"])
    parser.add_argument("--decision", choices=["accepted", "rejected"])
    parser.add_argument("--outcome", choices=["done", "error"])
    parser.add_argument("--retries", type=int)
    parser.add_argument("--orchestra", action="store_true", help="Conductor reports skill use")
    for field in REPORT[:9]:
        parser.add_argument("--" + field)
    args = parser.parse_args()
    try:
        marks = report(args)
    except ValueError as exc:
        parser.error(str(exc))
    if args.history and any(
        (
            marks,
            args.child,
            args.expect,
            args.mark,
            args.decision,
            args.tests,
            args.outcome,
            args.retries is not None,
            args.discover,
            args.project,
        )
    ):
        parser.error("History is read only")
    DB.parent.mkdir(exist_ok=True)
    with sqlite3.connect(DB) as db:
        if not args.history:
            sync(db, home(), args.session, args.project, args.child, args.discover)
            if args.expect:
                target = uid(args.mark or args.session)
                row = db.execute(
                    "SELECT data FROM orchestra_sessions WHERE root=? AND id=?",
                    (uid(args.session), target),
                ).fetchone()
                actual = json.loads(row[0]).get("current") if row else None
                if actual != args.expect:
                    parser.error("Runtime model/effort unavailable or mismatched")
            if marks:
                target = uid(args.mark or args.session)
                if not db.execute(
                    "UPDATE orchestra_sessions SET data=json_patch(data,?) WHERE root=? AND id=?",
                    (json.dumps(marks), uid(args.session), target),
                ).rowcount:
                    parser.error("Unregistered thread")
        data = summary(db, focus=None if args.history else uid(args.session))
        output = data if args.detail else compact(data)
        if args.expect and not args.history:
            output["verified"] = actual
        print(json.dumps(output, ensure_ascii=False))


if __name__ == "__main__":
    main()
