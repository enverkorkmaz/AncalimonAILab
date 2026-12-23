"""Offline matched benchmark. Run with a JSON file (or '-' for stdin).

Each record has id, arm (A-D), task, commit, criteria, conditions, model
(actual collector model ID), effort, runs (summary's runs array), wall_seconds,
verdict (accepted/rejected), tests (passed/failed), unnecessary_delegations,
retry_costs (tokens, wall_seconds, already included in runs/wall_seconds),
and optionally quota_delta (reliable, isolated, five_hour, weekly; percentage
points consumed). Null or absent measurements are unknown. A/C use the same
Astra model ID and B/D the same distinct Sol ID; only direct and conductor models are fixed.
"""

import argparse
import json
import math
import sys


ARMS = {"A": ("Astra", "direct"), "B": ("Sol", "direct"),
        "C": ("Astra", "orchestra"), "D": ("Sol", "orchestra")}
FIELDS = ("input", "cached", "uncached", "output", "reasoning", "total")
ROLES = ("direct", "conductor", "worker", "unknown")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(value, seen, kind):
    require(isinstance(value, str) and bool(value.strip()), f"Missing {kind} ID")
    require(value not in seen, f"Duplicate {kind} ID: {value}")
    seen.add(value)


def measure(value, name, integer=False):
    if value is None:
        return None
    require(type(value) in (int, float) and value >= 0 and
            (type(value) is int or math.isfinite(value)) and
            (not integer or type(value) is int), f"Invalid {name}")
    return value


def known_sum(values):
    values = list(values)
    return None if None in values else sum(values)


def tokens(agent):
    result = {key: measure(agent.get(key), key, integer=True)
              for key in FIELDS if key != "uncached"}
    cached, incoming = result["cached"], result["input"]
    result["uncached"] = None
    if cached is not None and incoming is not None:
        require(cached <= incoming, "Cached tokens exceed input tokens")
        result["uncached"] = incoming - cached
    return result


def token_sum(rows):
    return {key: known_sum(row[key] for row in rows) for key in FIELDS}


def object_field(record, name):
    value = record.get(name)
    require(value is None or isinstance(value, dict), f"Invalid {name}")
    return value or {}


def trial_metrics(trial, mode, run_ids, threads):
    runs = trial.get("runs")
    require(isinstance(runs, list), "Expected summary runs array")
    agents = []
    for run in runs:
        require(isinstance(run, dict), "Invalid run")
        identity(run.get("id"), run_ids, "run")
        require(run.get("mode") in (None, mode), "Run mode mismatch")
        require(isinstance(run.get("agents"), list), "Expected agents array")
        anonymous_lanes = set()
        for agent in run["agents"]:
            require(isinstance(agent, dict), "Invalid agent")
            if agent.get("thread") is not None:
                identity(agent["thread"], threads, "thread")
            else:
                lane_key = json.dumps(agent.get("lane"), sort_keys=True)
                require(lane_key not in anonymous_lanes, "Duplicate anonymous agent lane")
                anonymous_lanes.add(lane_key)
            lane = agent.get("lane")
            if mode == "direct":
                require(not agent.get("parent"), "Direct trial contains a child agent")
                role = "direct"
            elif lane == "conductor" or (lane == "lead" and not agent.get("parent")):
                role = "conductor"
            else:
                role = "worker" if lane or agent.get("parent") else "unknown"
            require(agent.get("model_evidence") == "observed" and agent.get("model")
                    and agent.get("effort"), "Missing runtime model/effort")
            if role in ("direct", "conductor"):
                require(agent["model"] == trial["model"] and agent["effort"] == "medium",
                        "Benchmark root model/effort mismatch")
            agents.append((role, tokens(agent)))
    require(sum(role in ("direct", "conductor") for role, _ in agents) == 1,
            "Expected one benchmark root")
    unknown = dict.fromkeys(FIELDS)
    verdict, tests = trial.get("verdict"), trial.get("tests")
    require(verdict in (None, "accepted", "rejected"), "Invalid verdict")
    require(tests in (None, "passed", "failed"), "Invalid tests")
    retries = object_field(trial, "retry_costs")
    quota = object_field(trial, "quota_delta")
    return {
        "tokens": token_sum([row for _, row in agents]) if agents else unknown,
        "roles": {role: token_sum([row for name, row in agents if name == role])
                  if agents else unknown for role in ROLES},
        "verdict": verdict, "tests": tests,
        "wall_seconds": measure(trial.get("wall_seconds"), "wall_seconds"),
        "unnecessary_delegations": measure(trial.get("unnecessary_delegations"),
                                           "unnecessary_delegations", integer=True),
        "retry_tokens": measure(retries.get("tokens"), "retry tokens", integer=True),
        "retry_wall_seconds": measure(retries.get("wall_seconds"), "retry wall_seconds"),
        "quota_delta": {window: measure(quota.get(window), window)
                        if quota.get("reliable") is True and quota.get("isolated") is True
                        else None for window in ("five_hour", "weekly")},
    }


def aggregate(rows):
    total = token_sum([row["tokens"] for row in rows])
    accepted = sum(row["verdict"] == "accepted" for row in rows)
    rejected = sum(row["verdict"] == "rejected" for row in rows)
    unknown = len(rows) - accepted - rejected
    return {
        "trials": len(rows), "accepted": accepted, "rejected": rejected,
        "unknown_verdict": unknown,
        "success_rate": accepted / len(rows) if not unknown else None,
        "tokens_per_accepted": total["total"] / accepted
        if accepted and not unknown and total["total"] is not None else None,
        "tokens": total,
        "roles": {role: token_sum([row["roles"][role] for row in rows]) for role in ROLES},
        "tests": {status or "unknown": sum(row["tests"] == status for row in rows)
                  for status in ("passed", "failed", None)},
        **{key: known_sum(row[key] for row in rows) for key in
           ("wall_seconds", "unnecessary_delegations", "retry_tokens", "retry_wall_seconds")},
        "quota_delta": {window: known_sum(row["quota_delta"][window] for row in rows)
                        for window in ("five_hour", "weekly")},
    }


def benchmark(trials):
    require(isinstance(trials, list) and bool(trials), "Expected nonempty trial array")
    groups = {arm: [] for arm in ARMS}
    models = {}
    trial_ids, run_ids, threads = set(), set(), set()
    match = None
    for trial in trials:
        require(isinstance(trial, dict), "Invalid trial")
        identity(trial.get("id"), trial_ids, "trial")
        arm = trial.get("arm")
        require(isinstance(arm, str) and arm in ARMS, "Invalid benchmark arm")
        family, mode = ARMS[arm]
        metadata = {key: trial.get(key) for key in ("task", "commit", "criteria", "conditions")}
        require(all(value is not None for value in metadata.values()), "Missing matching metadata")
        require(match is None or match == metadata, "Unmatched trial metadata")
        match = metadata
        model = trial.get("model")
        require(isinstance(model, str) and model.endswith("-" + family.lower()) and trial.get("effort") == "medium",
                "Expected explicit model and medium effort")
        require(models.setdefault(family, model) == model, "Model mismatch within benchmark family")
        groups[arm].append(trial_metrics(trial, mode, run_ids, threads))
    require(all(groups.values()), "All four arms are required")
    require(len(set(models.values())) == 2, "Astra and Sol must be distinct models")
    return {arm: {"family": family, "mode": mode, "model": models[family],
                  "effort": "medium", **aggregate(groups[arm])}
            for arm, (family, mode) in ARMS.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="JSON trial array file or '-' for stdin")
    args = parser.parse_args()
    try:
        if args.input == "-":
            trials = json.load(sys.stdin)
        else:
            with open(args.input, encoding="utf-8") as source:
                trials = json.load(source)
        print(json.dumps(benchmark(trials), indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()

