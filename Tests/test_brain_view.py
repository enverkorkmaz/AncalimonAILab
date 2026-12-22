import tempfile
import unittest
from pathlib import Path

from Lab.Backend.Brain import brain_view as view


class SourceLinks(unittest.TestCase):
    def test_relative_and_ambiguous_links(self):
        names = {"knowledge/a.md", "knowledge/sub/b.md", "notes/a.md"}
        self.assertEqual(view.resolve_note("knowledge/sub/b.md", "../a.md", names), "knowledge/a.md")
        self.assertEqual(view.resolve_note("knowledge/sub/b.md", "knowledge/a", names, True), "knowledge/a.md")
        self.assertIsNone(view.resolve_note("knowledge/sub/b.md", "a", names, True))
        for path in ("../../../a.md", "C:/a.md", "//host/a.md", "../a.md\\x", "file:///a.md"):
            self.assertIsNone(view.resolve_note("knowledge/sub/b.md", path, names))

    def test_external_urls(self):
        self.assertTrue(view.safe_url("https://example.com/commit/123"))
        for url in ("file:///etc/passwd", "javascript:alert(1)", "https://user:secret@example.com", "https://example.com/a b"):
            self.assertFalse(view.safe_url(url))


class SourcePrivacy(unittest.TestCase):
    def setUp(self):
        try:
            modules = view.runtime()
        except view.BrainUnavailable:
            self.skipTest("Installed Brain runtime is required for parser integration")
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name).resolve()
        self.reader = object.__new__(view.BrainReader)
        self.reader.root = root
        self.reader.core, self.reader.sync, self.reader.lint, self.reader.recap, self.reader.projection, self.reader.writelog = modules
        self.reader.allowed = self.reader.recap.source_filter(root, None)
        (root / "knowledge").mkdir()
        (root / "notes").mkdir()
        self.write("knowledge/visible.md", '{"visibility":"internal","kind":"fact"}', "# Visible\n[Source](../notes/source.md)\n[Private](private.md)\n[External](https://example.com/proof)")
        self.write("notes/source.md", '{}', "# Source")
        self.write("knowledge/private.md", '{"visibility":"private"}', "private body")
        self.write("knowledge/alias.md", 'private: true', "private alias")
        self.write("knowledge/untrusted.md", '{"trust":"untrusted"}', "untrusted body")
        self.write("knowledge/rejected.md", '{"kind":"inference","validity":"rejected"}', "rejected body")
        self.write("knowledge/bad.md", '{broken', "bad metadata")

    def write(self, name, metadata, body):
        (self.reader.root / name).write_text(f"---\n{metadata}\n---\n{body}\n", encoding="utf-8")

    def test_catalog_and_detail_filter(self):
        notes = self.reader.notes()
        self.assertEqual(set(notes), {"knowledge/visible.md", "notes/source.md"})
        refs, urls = self.reader.references(notes["knowledge/visible.md"], notes)
        self.assertEqual([ref["source"] for ref in refs], ["notes/source.md"])
        self.assertEqual(urls, [{"url": "https://example.com/proof"}])
        self.assertIsNone(self.reader.detail(view.identity("knowledge/private.md")))
        self.assertIsNone(self.reader.detail("../../private.md"))
        detail = self.reader.detail(view.identity("knowledge/visible.md"))
        self.assertIn("# Visible", detail["body"])
        self.assertEqual(detail["source"], "knowledge/visible.md")
        self.assertEqual(len(detail["sha256"]), 64)
        self.write("knowledge/visible.md", '{"visibility":"private"}', "# Now private")
        self.assertIsNone(self.reader.detail(view.identity("knowledge/visible.md")))
