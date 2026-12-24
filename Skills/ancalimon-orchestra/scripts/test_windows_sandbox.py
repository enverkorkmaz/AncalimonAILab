from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from check_windows_sandbox import check, IncompatibleSetup


class SandboxReuse(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.config = self.home / "config.toml"
        self.config.write_text('[windows]\nsandbox = "elevated"', encoding="utf-8")
        self.marker = self.home / ".sandbox/setup_marker.json"
        self.marker.parent.mkdir()
        self.marker.write_text(json.dumps(dict(
            created_at="2026-01-02T00:00:00+00:00",
            offline_username="CodexSandboxOffline",
            online_username="CodexSandboxOnline",
        )), encoding="utf-8")
        self.before = datetime(2026, 1, 1, tzinfo=timezone.utc)

    def test_default_and_same_home(self):
        for override in (None, str(self.home)):
            check(self.home, override, lambda: [self.before] * 2)

    def test_other_home_stops_before_inspection(self):
        other = self.home / "other"
        with self.assertRaisesRegex(IncompatibleSetup, "CODEX_HOME"):
            check(self.home, str(other), self.fail)
        self.assertFalse(other.exists())

    def test_incomplete_or_newer_accounts(self):
        for times in ([self.before], [self.before, self.before.replace(day=3)]):
            with self.assertRaises(IncompatibleSetup):
                check(self.home, None, lambda: times)

    def test_missing_setup_is_not_created(self):
        self.marker.unlink()
        with self.assertRaises(FileNotFoundError):
            check(self.home, None, self.fail)
        self.assertFalse(self.marker.exists())

    def test_weaker_config_rejected(self):
        self.config.write_text('[windows]\nsandbox = "unelevated"', encoding="utf-8")
        with self.assertRaises(IncompatibleSetup):
            check(self.home, None, self.fail)
