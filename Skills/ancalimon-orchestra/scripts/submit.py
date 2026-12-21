"""Submit a Conductor plan to the existing local Fleet. One request, no automatic retry."""

import argparse
import json
import os
import sys
from http.client import HTTPConnection
from uuid import UUID


def submit(plan, thread, write=False):
    # No proxy, redirect or user-supplied destination for the local anti-CSRF key.
    addr = "127.0.0.1", 8741
    if (
        not isinstance(plan, dict)
        or not plan.get("lanes")
        or not all(
            isinstance(a, dict) and a.get("model") and a.get("effort")
            for a in plan["lanes"]
        )
    ):
        raise ValueError("Each lane requires model and effort")
    body = json.dumps(
        {
            "task": plan["reason"],
            "parallel": True,
            "write": write,
            "auto_memory": False,
            "conductor": str(UUID(thread)),
            "plan": plan,
        }
    )
    client = HTTPConnection(*addr, timeout=10)
    try:
        client.request("GET", "/events")
        with client.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(response.status)
            key = json.loads(
                next(line[6:] for line in response if line.startswith(b"data: "))
            )["key"]
    finally:
        client.close()
    client = HTTPConnection(*addr, timeout=10)
    try:
        client.request(
            "POST", "/runs", body, {"X-Fleet": key, "Content-Type": "application/json"}
        )
        with client.getresponse() as response:
            if response.status != 200:
                raise RuntimeError(response.status)
            return json.load(response)["id"]
    finally:
        client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    print(submit(json.load(sys.stdin), os.environ["CODEX_THREAD_ID"], args.write))
