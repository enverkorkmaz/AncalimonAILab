import unittest
from unittest.mock import AsyncMock, patch

from Lab.Backend.Fleet.integration import Integration, scopes


class IntegrationChecks(unittest.IsolatedAsyncioTestCase):
    def test_assignment_boundaries(self):
        for other in ("main.tsx", "../other.py", "AGENTS.md"):
            with self.subTest(other=other), self.assertRaises(ValueError):
                scopes({"lanes":[{"file":"main.tsx"},{"file":other}]})
        self.assertEqual(scopes({"lanes":[{"file":"main.tsx"},{"file":"Fleet.tsx"}]}),
                         ["main.tsx", "Fleet.tsx"])

    async def test_no_merge_on_failure(self):
        for cause in ("test", "dirty", "moved"):
            with self.subTest(cause=cause):
                job = Integration({"id": 99}, lambda *args: None)
                job.base = "base"
                job.test = AsyncMock(side_effect=RuntimeError("test") if cause == "test" else None)
                job.clean_base = AsyncMock(return_value="new" if cause == "moved" else "base")
                outputs = ["", "intermediate", "", "", "revision", "dirty" if cause == "dirty" else ""]
                with patch("Lab.Backend.Fleet.integration.git", new=AsyncMock(side_effect=outputs)) as git:
                    with self.assertRaises(RuntimeError):
                        await job.merge(["first", "second"])
                    self.assertFalse(any("merge" in c.args for c in git.call_args_list))

    async def test_fast_forward_only_to_tested_revision(self):
        job = Integration({"id": 99}, lambda *args: None)
        job.base = "base"
        job.test = AsyncMock()
        job.clean_base = AsyncMock(return_value="base")
        outputs = ["", "intermediate", "", "", "verified", "", "", "verified", "", "", ""]
        with patch("Lab.Backend.Fleet.integration.git", new=AsyncMock(side_effect=outputs)) as git:
            await job.merge(["first", "second"])
            self.assertEqual(job.test.await_count, 2)
            job.test.assert_awaited_with(job.target, "Birleşik sürüm")
            self.assertEqual(git.call_args_list[6].args[1:], ("merge", "--ff-only", "verified"))
            self.assertEqual(job.run["merged"], "verified")

    async def test_cleanup_timeout_after_merge(self):
        job = Integration({"id": 99}, lambda *args: None)
        job.base = "base"
        job.test = AsyncMock()
        job.clean_base = AsyncMock(return_value="base")
        outputs = ["", "tested", "", "", "tested", TimeoutError(), ""]
        with patch("Lab.Backend.Fleet.integration.git", new=AsyncMock(side_effect=outputs)):
            await job.merge(["first"])
        self.assertEqual(job.run["merged"], "tested")
