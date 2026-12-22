import os
from pathlib import Path
import tempfile
import unittest

from checkpoint import checkpoint, git


class CheckpointTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(tmp.name)
        git("init", "-q")
        git("config", "user.name", "Test")
        git("config", "user.email", "test@example.invalid")
        git("config", "commit.gpgsign", "false")
        git("commit", "--allow-empty", "-m", "base")
        self.base = git("rev-parse", "HEAD")
        for name in ("a.txt", "b.txt", ".env.local"):
            Path(name).write_text("ready\n")

    def test_scope_and_stale_base(self):
        head = checkpoint(self.base, "first", ["a.txt"])
        self.assertEqual(git("ls-tree", "--name-only", head), "a.txt")
        with self.assertRaises(ValueError):
            checkpoint(self.base, "stale", ["b.txt"])
        self.assertEqual(git("rev-parse", "HEAD"), head)

    def test_preserve_staged(self):
        git("add", "b.txt")
        with self.assertRaises(ValueError):
            checkpoint(self.base, "other", ["a.txt"])
        self.assertEqual(git("diff", "--cached", "--name-only"), "b.txt")

    def test_private_paths_and_directories(self):
        Path("Brain").mkdir()
        Path("Brain/n.md").write_text("test")
        for path in (".", "Brain/n.md", ".env.local", "../a.txt", "*.txt"):
            with self.assertRaises(ValueError):
                checkpoint(self.base, "unsafe", [path])
        self.assertEqual(git("status", "--short").count("??"), 4)
