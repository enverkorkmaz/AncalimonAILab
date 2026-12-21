import json
import unittest
from unittest.mock import MagicMock, patch
from uuid import uuid4

import submit


class SubmitTests(unittest.TestCase):
    def test_read_only_contract(self):
        plan = {
            "reason": "test",
            "lanes": [
                {
                    "role": "check",
                    "task": "verify",
                    "model": "gpt-6.2-sol",
                    "effort": "medium",
                }
            ],
        }
        thread = str(uuid4())
        stream = MagicMock()
        stream.status = 200
        stream.__iter__.return_value = [b"id: 5", b'data: {"key":"fixture"}']
        result = MagicMock()
        result.status = 200
        result.read.return_value = b'{"id":6}'
        with patch.object(submit, "HTTPConnection") as client:
            client.return_value.getresponse.return_value.__enter__.side_effect = [
                stream,
                result,
            ]
            self.assertEqual(submit.submit(plan, thread), 6)
            self.assertEqual(client.call_args.args, ("127.0.0.1", 8741))
            method, path, body, headers = client.return_value.request.call_args.args
            self.assertEqual(
                (method, path, headers["X-Fleet"]), ("POST", "/runs", "fixture")
            )
            self.assertEqual(
                json.loads(body),
                {
                    "task": "test",
                    "conductor": thread,
                    "parallel": True,
                    "plan": plan,
                    "write": False,
                    "auto_memory": False,
                },
            )

    def test_no_implicit_model(self):
        with self.assertRaises(ValueError):
            submit.submit({"lanes": [{"task": "check"}]}, str(uuid4()))
