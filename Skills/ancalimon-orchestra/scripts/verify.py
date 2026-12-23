"""Run a trusted, ordered verification plan once. Logs stay local."""
import argparse
from dataclasses import dataclass
import json
import math
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time


@dataclass(frozen=True)
class Check:
    name: str
    argv: list[str]
    needs: tuple[str, ...] = ()
    timeout: float = 120
    evidence: str = "unittest"


def validate(plan):
    if not plan:
        raise ValueError("Empty plan")
    seen = set()
    for c in plan:
        if (not isinstance(c.name, str) or not c.name.strip() or c.name in seen
                or not isinstance(c.needs, (tuple, list))
                or any(n not in seen for n in c.needs)
                or not isinstance(c.argv, (list, tuple)) or not c.argv
                or not all(isinstance(a, str) and "\0" not in a for a in c.argv)
                or not c.argv[0].strip()
                or type(c.timeout) not in (int, float)
                or not math.isfinite(c.timeout) or c.timeout <= 0
                or not isinstance(c.evidence, str) or not c.evidence.strip()):
            raise ValueError(f"Invalid check or dependency: {c.name}")
        seen.add(c.name)


def evidence(result, tail, marker):
    if marker != "unittest":
        return "PASSED" if marker in tail else "NOT_RUN"
    summary = re.search(r"(?m)^Ran (\d+) tests? in [\d.]+s\s+(.+?)\s*\Z", tail)
    if not summary or not int(summary[1]):
        return "NOT_RUN"
    result["ran"] = int(summary[1])
    skipped = re.search(r"skipped=(\d+)", summary[2])
    if skipped and int(skipped[1]):
        result["skipped"] = int(skipped[1])
        return "SKIPPED"
    return "PASSED" if summary[2] == "OK" else "NOT_RUN"


def stop(proc):
    if proc.poll() is not None:
        return
    try:
        if os.name == "nt":
            subprocess.run([os.path.join(os.environ["SystemRoot"], "System32", "taskkill.exe"),
                            "/PID", str(proc.pid), "/T", "/F"], timeout=10,
                           capture_output=True, check=True)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
        proc.wait(timeout=10)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)


def execute(check, result, path):
    result["log"] = str(path)
    with path.open("x+b") as log:
        try:
            proc = subprocess.Popen(check.argv, stdin=subprocess.DEVNULL, stdout=log,
                                    stderr=subprocess.STDOUT, start_new_session=os.name != "nt")
        except OSError as error:
            result["reason"] = type(error).__name__
            return "BLOCKED"
        try:
            result["exit_code"] = proc.wait(timeout=check.timeout)
        except subprocess.TimeoutExpired:
            try:
                stop(proc)
            except (OSError, subprocess.SubprocessError):
                result["reason"] = "tree_cleanup_unconfirmed"
            return "TIMEOUT"
        except BaseException:
            stop(proc)
            raise
        size = log.seek(0, os.SEEK_END)
        log.seek(max(0, size - 8192))
        tail = log.read().decode("utf-8", errors="replace").replace("\r\n", "\n")
        # Python 3.12 unittest uses exit 5 for an empty suite.
        if (proc.returncode == 5 and check.evidence == "unittest"
                and re.search(r"(?m)^Ran 0 tests in [\d.]+s\s+NO TESTS RAN\s*\Z", tail)):
            result["ran"] = 0
            return "NOT_RUN"
        if proc.returncode:
            return "FAILED"
        return evidence(result, tail, check.evidence)


def run(checks, log_root):
    plan = list(checks)
    validate(plan)
    root = Path(log_root)
    root.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="verify-", dir=root))
    results = []
    passed = set()
    for index, check in enumerate(plan):
        start = time.monotonic()
        result = dict(name=check.name, exit_code=None, log=None)
        missing = [n for n in check.needs if n not in passed]
        if missing:
            result.update(status="BLOCKED", needs=missing)
        else:
            result["status"] = execute(check, result, folder / f"{index}.log")
        result["duration_seconds"] = round(time.monotonic() - start, 3)
        if result["status"] == "PASSED":
            passed.add(check.name)
        results.append(result)
    return dict(status="PASSED" if len(passed) == len(plan) else "FAILED", checks=results)


def lab_plan():
    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm") or "npm"
    tests = [sys.executable, "-m", "unittest", "discover"]
    return [
        Check("build", [npm, "run", "build"], evidence="built in"),
        Check("skill", tests + ["-s", "Skills/ancalimon-orchestra/scripts"]),
        Check("app", tests, needs=("build",)),
        Check("edge", ["node", "Tests/smoke.cjs"], needs=("build",),
              evidence="filters, Brain, theme OK"),
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", action="store_true", required=True,
                        help="Build and run skill, application and Edge checks from the Lab root")
    parser.parse_args()
    if not Path("Tests/smoke.cjs").is_file() or not Path("package.json").is_file():
        parser.error("Run from the physical Lab repository root")
    report = run(lab_plan(), ".runtime/verification")
    # Share the folder once. Individual log names map to plan indices.
    report["log_dir"] = str(Path(report["checks"][0]["log"]).parent.relative_to(Path.cwd()))
    for item in report["checks"]:
        if item["log"]:
            item["log"] = Path(item["log"]).name
    print(json.dumps(report, ensure_ascii=False))
    sys.exit(0 if report["status"] == "PASSED" else 1)
