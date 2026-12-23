"""Select one measurement per UUID, separately from task membership."""
from copy import deepcopy


def reconcile(runs, selected, fields):
    copies = {}
    for run in runs:
        for a in run["agents"]:
            if a["thread"]:
                copies.setdefault(a["thread"], []).append((run, a))

    def rank(item):
        r, a = item
        return (a["total"] is not None, a["usage_source"] == "codex_jsonl",
                (a.get("measured") or 0) * 1000 or a.get("end") or r.get("end")
                or a.get("start") or r.get("start") or 0, str(r["id"]))

    canonical = {}
    for thread, entries in copies.items():
        _, reading = max(entries, key=rank)
        # JSONL owns runtime and conductor metadata even on Fleet fallback.
        base = next((a for _, a in entries if a["source"] == "registered_cli"), reading)
        a = deepcopy(base)
        for k in (*fields, "measured", "usage_source", "derived", "usage_kind"):
            a[k] = reading.get(k)
        a["sources"] = sorted({item["source"] for _, item in entries})
        if a["total"] is None:
            a["usage_kind"] = None
        observed = [item for _, item in entries if item["model_evidence"] == "observed"]
        for k in ("model", "effort"):
            values = {item[k] for item in observed if item.get(k)}
            if len(values) > 1:
                a.update(verified=False, model_evidence="conflicting")
                a[k] = None
            elif values and a["model_evidence"] in ("unknown", "requested"):
                a[k] = next(iter(values))
        if any(item["model_evidence"] == "mixed" for _, item in entries):
            a.update(model=None, verified=None, model_evidence="mixed")
        parents = {item["parent"] for _, item in entries if item.get("parent")}
        if len(parents) > 1 or thread in parents:
            a.update(parent=None, parent_conflict=True)
        elif parents and not a.get("parent"):
            a.update(parent=next(iter(parents)), parent_source="fleet")
        canonical[thread] = a

    seen = set()
    # Prefer the registered group when both memberships are visible.
    for r in sorted(selected, key=lambda r: r["source"] != "registered_cli"):
        agents = []
        r["shared_threads"] = []
        for item in r["agents"]:
            thread = item["thread"]
            if thread and thread in seen:
                r["shared_threads"].append(thread)
                continue
            if thread:
                seen.add(thread)
            a = canonical.get(thread, item)
            i, c = a.get("input"), a.get("cached")
            a["uncached"] = i-c if None not in (i, c) and c <= i else None
            agents.append(a)
        r["agents"] = agents
