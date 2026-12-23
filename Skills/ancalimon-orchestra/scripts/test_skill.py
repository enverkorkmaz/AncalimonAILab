from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SkillContract(unittest.TestCase):
    def test_header_and_references(self):
        source = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(source.startswith("---\nname: ancalimon-orchestra\n"))
        self.assertIn("v1.1", source)
        self.assertIn("turn_context", source)
        self.assertIn("doğrudan tamamla", source)
        for doc in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")]:
            text = doc.read_text(encoding="utf-8")
            self.assertNotIn("submit.py", text)
            for link in re.findall(r"\]\(([^)]+)\)", text):
                if "://" not in link:
                    target = doc.parent / link.split("#")[0]
                    self.assertTrue(target.is_file(), link)

    def test_cli_fields(self):
        source = (ROOT / "references/kayit.md").read_text(encoding="utf-8")
        for flag in ("--expect", "--role", "--selection", "--delegation", "--child",
                     "--tests", "--decision", "--orchestra"):
            self.assertIn(flag, source)
