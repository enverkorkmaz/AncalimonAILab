"""Compare requested and actual models of a Claude Code session's subagents."""
import argparse
import json
from pathlib import Path
import re
import sys

FAMILIES = ("fable", "opus", "sonnet", "haiku")


def records(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue  # A live transcript can end in a partial line.
            if isinstance(record, dict):
                yield record


def blocks(record):
    content = (record.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def matches(requested, actual):
    if requested in FAMILIES:
        return requested in actual.split("-")
    return actual == requested


def inspect(transcript, only=None):
    folder = transcript.with_suffix("") / "subagents"
    files = sorted(folder.rglob("agent-*.jsonl"))
    calls = {}
    for path in [transcript, *files]:
        for record in records(path):
            for block in blocks(record):
                if block.get("type") == "tool_use" and block.get("name") == "Agent":
                    calls[block["id"]] = (block.get("input") or {}).get("model")
    results = []
    linked = set()
    for path in files:
        agent = path.stem.removeprefix("agent-")
        try:
            meta = json.loads(path.with_suffix(".meta.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            meta = {}
        call = meta.get("toolUseId")
        linked.add(call)
        if only and agent != only:
            continue
        requested = calls.get(call)
        actual = sorted({(r.get("message") or {}).get("model") for r in records(path)
                         if r.get("type") == "assistant"} - {None, "<synthetic>"})
        if call not in calls or not actual:
            status = "NO_EVIDENCE"
        elif not requested:
            status = "UNSPECIFIED"
        else:
            status = "OK" if all(matches(requested, a) for a in actual) else "MISMATCH"
        results.append(dict(agent=agent, requested=requested, actual=actual, status=status))
    if not only:
        results += [dict(agent=None, requested=calls[c], actual=[], status="NO_EVIDENCE")
                    for c in calls if c not in linked]
    return results


def main(argv=None, root=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session", required=True)
    parser.add_argument("--agent")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", args.session):
        parser.error("--session must be a UUID")
    root = root or Path.home() / ".claude/projects"
    found = list(root.glob(f"*/{args.session}.jsonl"))
    if len(found) != 1:
        print(json.dumps(dict(status="NO_EVIDENCE", transcripts=len(found))))
        return 1
    agents = inspect(found[0], args.agent)
    ok = bool(agents) and all(a["status"] == "OK" for a in agents)
    print(json.dumps(dict(status="OK" if ok else "CHECK" if agents else "NO_AGENTS",
                          agents=agents), indent=1))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
