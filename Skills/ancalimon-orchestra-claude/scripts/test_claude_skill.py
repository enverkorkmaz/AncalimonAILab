import contextlib
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

import check_models

ROOT = Path(__file__).resolve().parents[1]
SESSION = "00000000-0000-0000-0000-000000000001"


class CheckModels(unittest.TestCase):
    def run_case(self, requested, actual, spawn=True, extra=()):
        with tempfile.TemporaryDirectory() as temp:
            project = Path(temp) / "project"
            agents = project / SESSION / "subagents"
            agents.mkdir(parents=True)
            call = dict(type="tool_use", id="t1", name="Agent",
                        input=dict(prompt="PRIVATE", **({"model": requested} if requested else {})))
            (project / f"{SESSION}.jsonl").write_text(
                json.dumps(dict(type="assistant", message=dict(content=[call]))) + '\n{"partial',
                encoding="utf-8")
            if spawn:
                (agents / "agent-a1.meta.json").write_text('{"toolUseId": "t1"}', encoding="utf-8")
                (agents / "agent-a1.jsonl").write_text("\n".join(json.dumps(
                    dict(type="assistant", message=dict(model=m, content=[]))) for m in actual),
                    encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = check_models.main(["--session", SESSION, *extra], Path(temp))
            self.assertNotIn("PRIVATE", out.getvalue())
            return code, json.loads(out.getvalue())

    def test_statuses(self):
        for requested, actual, code, status in (
                ("sonnet", ["claude-sonnet-5-6", "<synthetic>"], 0, "OK"),
                ("claude-opus-5-6", ["claude-opus-5-6"], 0, "OK"),
                ("claude-opus-5-6", ["claude-opus-5-5"], 1, "MISMATCH"),
                ("sonnet", ["claude-sonnet-5-6", "claude-opus-5-6"], 1, "MISMATCH"),
                (None, ["claude-opus-5-6"], 1, "UNSPECIFIED"),
                ("haiku", [], 1, "NO_EVIDENCE")):
            with self.subTest(requested=requested, actual=actual):
                result = self.run_case(requested, actual)
                self.assertEqual((result[0], result[1]["agents"][0]["status"]), (code, status))

    def test_missing_transcript_or_agent(self):
        code, report = self.run_case("haiku", [], spawn=False)
        self.assertEqual((code, report["agents"][0]["status"]), (1, "NO_EVIDENCE"))
        code, report = self.run_case("sonnet", ["claude-sonnet-5-6"], extra=("--agent", "nope"))
        self.assertEqual((code, report["status"]), (1, "NO_AGENTS"))


class SkillFiles(unittest.TestCase):
    def test_manual_only_and_links(self):
        source = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(source.startswith("---\nname: ancalimon-orchestra-claude\n"))
        self.assertIn("\ndisable-model-invocation: true\n", source)
        for doc in [*ROOT.glob("*.md"), *(ROOT / "references").glob("*.md")]:
            for link in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                if "://" not in link:
                    self.assertTrue((doc.parent / link.split("#")[0]).is_file(), link)

    def test_shared_helpers_exist(self):
        for name in ("verify.py", "checkpoint.py"):
            self.assertTrue((ROOT.parent / "ancalimon-orchestra/scripts" / name).is_file())


if __name__ == "__main__":
    unittest.main()
