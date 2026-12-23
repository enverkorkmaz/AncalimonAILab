"""Opt-in rollout projection. Never persist tool arguments, output or message text."""
import hashlib
import json
import re
from pathlib import Path

from . import collector as c


def digest(*fields):
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()[:32]


def reading(p):
    # Only simple successful shell reads of existing, tracked-area source paths.
    if p.get("name") not in ("shell_command", "exec_command"):
        return
    try:
        args = c.obj(json.loads(p.get("arguments") or "{}"))
    except (TypeError, ValueError):
        return
    command = args.get("cmd") or args.get("command")
    if not isinstance(command, str) or args.get("workdir") or args.get("cwd"):
        return
    m = re.fullmatch(
        r"(?i)(?:Get-Content|cat)\s+(?:-LiteralPath\s+)?[\"']?([a-z0-9_./\\-]+)[\"']?"
        r"(?:\s*\|\s*Select-Object(?:\s+-Skip (\d{1,7}))?\s+-First (\d{1,7}))?\s*", command)
    if not m:
        return
    path = Path(m[1].replace("\\", "/"))
    root = c.DB.parents[1]
    if (not path.parts or path.parts[0] not in {"Lab", "Tests", "Skills"}
            or any(x.startswith(".") for x in path.parts)
            or path.suffix not in {".py", ".tsx", ".ts", ".css", ".cjs"}
            or (root / path).resolve() != root / path or not (root / path).is_file()):
        return
    skip = int(m[2] or 0)
    return [path.as_posix(), skip + 1, skip + int(m[3]) if m[3] else None]


def consume(a, s, event, thread):
    at = c.stamp(event.get("timestamp"))
    if at is None:
        return
    ms = int(at * 1000)
    kind = event.get("type")
    p = c.obj(event.get("payload"))
    typ = p.get("type")
    model, effort = s.get("current", [None, None])
    turns = a.setdefault("turns", [])
    if kind == "session_meta":
        a["local"] = isinstance(p.get("cwd"), str) and p["cwd"].replace("\\", "/").lower() == c.DB.parents[1].as_posix().lower()
    if kind == "event_msg" and typ == "task_started":
        key = digest(p.get("turn_id") or ms)
        if key not in a.setdefault("started", {}):
            a["started"][key] = len(turns)
            turns.append(dict(start=ms, end=None, status="running"))
        return
    if kind == "event_msg" and typ in ("task_complete", "turn_aborted", "task_failed") and turns:
        turns[-1].update(end=ms, status="done" if typ == "task_complete" else "error")
        return
    meta = dict(at=ms, model=model, effort=effort, turn=len(turns))
    if kind == "compacted" or (kind == "event_msg" and typ == "context_compacted"):
        marks = a.setdefault("compact", {})
        position = len(a.get("calls", []))
        previous = a.get("last_compaction")
        if not previous or previous == [kind, position] or previous[1] != position:
            marks.setdefault(str(ms), meta)
        a["last_compaction"] = [kind, position]
    if kind == "response_item":
        key = digest(p.get("call_id") or p.get("id") or ms)
        tools = a.setdefault("tools", {})
        if typ in ("function_call", "custom_tool_call", "local_shell_call", "web_search_call"):
            if a.get("local"):
                meta["read"] = reading(p)
            tools.setdefault(key, meta)
        elif typ in ("function_call_output", "custom_tool_call_output"):
            output = p.get("output")
            if isinstance(output, list):
                parts = [x["text"] for x in output if isinstance(c.obj(x).get("text"), str)]
                output = "".join(parts) if parts else None
            if key in tools and isinstance(output, str):
                item = tools[key]
                item["chars"] = len(output)
                item["truncated"] = bool(re.search(r"\d+ tokens truncated|Warning: truncated output", output))
                if item.get("read") and not re.search(r"(?m)^Process exited with code 0\s*$", output):
                    item.pop("read")
                item["complete"] = True
        return
    if kind == "token_usage_record":
        if p.get("thread_id") and p["thread_id"] != thread:
            return
        last, absolute = p.get("usage"), p.get("thread_token_usage")
        meta["model"] = c.model(p.get("model")) or model
    elif kind == "event_msg" and typ == "token_count":
        info = c.obj(p.get("info"))
        last, absolute = info.get("last_token_usage"), info.get("total_token_usage")
    else:
        return
    values = c.usage(last)
    total = c.usage(absolute)["total"]
    if all(values[k] is None for k in c.FIELDS):
        return
    # Modern rollouts emit both representations. Bind both aliases even on replay.
    keys = []
    if p.get("response_id"):
        keys.append(digest(p["response_id"]))
    if total is not None and (kind == "event_msg" or not keys):
        keys.append(kind + str(total))
    if not keys:
        keys.append(digest(ms, values))
    # Compaction can advance thread_token_usage without advancing total_token_usage.
    # Never compare absolute values across producers. Pair their adjacent per-call
    # records instead, including after resume with an inherited absolute baseline.
    signature = digest({k: values[k] for k in c.FIELDS}, len(turns))
    previous = a.pop("mirror", None)
    if previous and previous[0] != kind and previous[1] == signature:
        keys.append(previous[2])
    elif kind == "token_usage_record" or not any(k in a.get("seen", {}) for k in keys):
        a["mirror"] = [kind, signature, keys[0]]
    seen = a.setdefault("seen", {})
    existing = next((seen[k] for k in keys if k in seen), None)
    calls = a.setdefault("calls", [])
    for key in keys:
        seen.setdefault(key, existing if existing is not None else len(calls))
    if existing is not None:
        return
    inp, cached = values["input"], values["cached"]
    values["uncached"] = inp - cached if None not in (inp, cached) and inp >= cached else None
    calls.append(dict(meta, **values, n=len(calls) + 1))


def totals(calls, *, series=True):
    result = {}
    for field in (*c.FIELDS, "uncached"):
        values = [p[field] for p in calls]
        result[field] = sum(values) if values and None not in values else None
    result["count"] = len(calls) or None
    result["hit"] = (result["cached"] / result["input"] if result["input"]
                     and result["cached"] is not None and result["cached"] <= result["input"] else None)
    if not series:
        return result
    inp = [p["input"] for p in calls]
    first, last = (inp[0], inp[-1]) if inp else (None, None)
    return dict(result, first=first, last=last,
                peak=max(inp) if inp and None not in inp else None,
                average=result["input"] / len(inp) if result["input"] is not None else None,
                growth=last / first if first and last is not None else None)


def efficiency(tools):
    outputs = [t for t in tools if t.get("complete")]
    files = {}
    for t in outputs:
        if t.get("read"):
            path, first, last = t["read"]
            files.setdefault(path, []).append((first, last))
    reads = []
    for path, ranges in files.items():
        end, overlaps = 0, 0
        for first, last in sorted(ranges, key=lambda pair: pair[0]):
            if last is not None:
                overlaps += first <= end
                end = max(end, last)
        reads.append(dict(path=path, count=len(ranges), overlaps=overlaps))
    return dict(outputs=len(outputs), chars=sum(t["chars"] for t in outputs) if outputs else None,
                truncated=sum(t["truncated"] for t in outputs) if outputs else None,
                largest=[dict(at=t["at"], chars=t["chars"]) for t in
                         sorted(outputs, key=lambda t: -t["chars"])[:5]],
                reads=sorted(reads, key=lambda r: -r["count"])[:12])


def report(db, root=None, turn=None, model=None, agent=None):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='orchestra_sessions'").fetchone():
        return {"sessions": [], "agents": []}
    sessions = [dict(id=i, project=p, brief=b, start=t) for i,p,b,t in db.execute(
        "SELECT id,json_extract(data,'$.project'),json_extract(data,'$.brief'),"
        "json_extract(data,'$.start') FROM orchestra_sessions WHERE id=root ORDER BY 4 DESC")]
    if not sessions:
        return {"sessions": [], "agents": []}
    root = root or sessions[0]["id"]
    rows = {i: json.loads(raw) for i,raw in db.execute(
        "SELECT id,data FROM orchestra_sessions WHERE root=?", (root,))}
    if root not in rows:
        raise ValueError("Unknown session")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name='context_economy'").fetchone():
        return dict(root=root, sessions=sessions, agents=[], turns=[], models=[], groups=[], stats=totals([]))
    data = {i: json.loads(raw) for i,raw in db.execute(
        "SELECT id,metrics FROM context_economy JOIN orchestra_sessions USING(id) WHERE root=?", (root,))}
    turns = data.get(root, {}).get("turns", [])
    window = turns[turn-1] if turn and 0 < turn <= len(turns) else None
    if turn and not window:
        raise ValueError("Unknown turn")
    choices = [dict(id=i,role=s.get("role")) for i,s in rows.items()]
    agents, all_calls, groups, models = [], [], {}, set()
    for i, s in sorted(rows.items(), key=lambda row: row[0] != root):
        a = data.get(i, {})
        def inside(p):
            if not window:
                return True
            if i == root:
                return p["turn"] == turn
            return window["start"] <= p["at"] <= (window["end"] or float("inf"))
        points = [p for p in a.get("calls", []) if inside(p)]
        models.update(p["model"] for p in points if p["model"])
        def selected(p):
            return inside(p) and (not model or p["model"] == model)
        calls = [p for p in points if selected(p)]
        tools = [p for p in a.get("tools", {}).values() if selected(p)]
        if (agent and agent != i) or ((model or window) and not calls and not tools and (model or i != root)):
            continue
        role = s.get("role") or ("Conductor" if i == root else "Worker")
        for key, name in (("role", role), ("side", "Conductor" if i == root else "Worker")):
            groups.setdefault((key, name), ([], []))[0].extend(calls)
            groups[key, name][1].extend(tools)
        for records, index in ((calls, 0), (tools, 1)):
            for p in records:
                groups.setdefault(("model", p["model"] or "Bilinmiyor"), ([], []))[index].append(p)
        all_calls.extend(calls)
        life = window if window and i == root else s
        failed = {n for n,t in enumerate(a.get("turns", []),1) if t["status"] == "error"}
        agents.append(dict(id=i, parent=s.get("parent"), role=role,
            report={k:s[k] for k in c.REPORT if k in s}, calls=calls, stats=totals(calls),
            status=life.get("status"), start=life.get("start"), end=life.get("end"),
            tools=len(tools) if a else None, efficiency=efficiency(tools),
            failed=totals([p for p in calls if p["turn"] in failed])["total"],
            compactions=[m["at"] for m in a.get("compact", {}).values() if inside(m)],
            absolute=s.get("usage"), malformed=s.get("malformed", 0), available=bool(a)))
    return dict(root=root, choices=choices, sessions=sessions, turns=turns, agents=agents, models=sorted(models),
                stats=totals(all_calls, series=False), groups=[dict(kind=k,name=n,stats=totals(calls, series=False),tools=len(tools))
                    for (k,n),(calls,tools) in groups.items()])
