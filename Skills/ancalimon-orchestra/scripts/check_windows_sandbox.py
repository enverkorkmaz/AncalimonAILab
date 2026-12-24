"""Read-only preflight for the Lab's existing Windows elevated sandbox."""
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
import tomllib


class IncompatibleSetup(ValueError):
    pass


def account_times():
    # Only public account metadata. Never pass marker content as shell input.
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    query = """
    $ErrorActionPreference = 'Stop'
    Get-LocalUser -Name CodexSandboxOffline,CodexSandboxOnline | ForEach-Object {
        if (-not $_.Enabled -or -not $_.PasswordLastSet) { throw 'Account unavailable' }
        $_.PasswordLastSet.ToUniversalTime().ToString('o')
    }
    """
    output = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-Command", query],
                            capture_output=True, check=True, timeout=10)
    return [datetime.fromisoformat(line) for line in output.stdout.decode("ascii").splitlines()]


def check(home, override, read_times):
    if override and Path(override).resolve() != home.resolve():
        raise IncompatibleSetup("Unexpected CODEX_HOME")
    config = tomllib.loads((home / "config.toml").read_text(encoding="utf-8-sig"))
    if config.get("windows", {}).get("sandbox") != "elevated":
        raise IncompatibleSetup("Expected elevated sandbox")
    marker = json.loads((home / ".sandbox/setup_marker.json").read_text(encoding="utf-8-sig"))
    if (marker["offline_username"], marker["online_username"]) != (
            "CodexSandboxOffline", "CodexSandboxOnline"):
        raise IncompatibleSetup("Unexpected sandbox accounts")
    created = datetime.fromisoformat(marker["created_at"])
    times = read_times()
    if len(times) != 2 or any(t > created for t in times):
        raise IncompatibleSetup("Sandbox accounts changed since setup")


if __name__ == "__main__":
    try:
        check(Path.home() / ".codex", os.environ.get("CODEX_HOME"), account_times)
    except IncompatibleSetup as exc:
        sys.exit(f"STOP: {exc}. No setup attempted.")
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        print(f"STOP ({type(exc).__name__}): check CODEX_HOME, elevated setup and account state. "
              "No setup attempted.", file=sys.stderr)
        sys.exit(1)
    print("Existing Windows elevated sandbox metadata consistent.")
