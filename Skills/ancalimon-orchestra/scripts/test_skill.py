from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


class SkillContract(unittest.TestCase):
    def test_header_and_references(self):
        source = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(source.startswith("---\nname: ancalimon-orchestra\n"))
        self.assertIn("v1.2.1", source)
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

    def test_scenario_guidance(self):
        # Policy presence only. This does not predict a model's decisions.
        roles, ops, log = [(ROOT / "references" / f"{name}.md").read_text(encoding="utf-8")
                           for name in ("roller", "operasyon", "kayit")]
        main = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        cases = {
            "wait": (ops, "aynı tanıtıcıyla uzun bekle", "tekrar başlatma"),
            "coverage": (ops, "Kapsamı küçültme", "Her çıkış kodunu koru", "NOT_RUN"),
            "ownership": (roles, "Worker kendi hedef testini", "birleşik regresyon"),
            "evidence": (log, "--tests passed yalnız", "bekleme alt kümesini toplama"),
            "css": (roles, "Basit CSS", "doğrudan çözülebilir"),
            "local bug": (roles, "tek dosya hatası doğrudan"),
            "early split": (main, "derin araştırma ve koddan önce", "sahipleri"),
            "api and ui": (roles, "backend", "frontend", "paralel ilerleyebilir"),
            "calculation": (roles, "Hesaplama", "bağımsız test", "ayrı dosyalarda"),
            "dependency": (roles, "önce şemayı doğrula, sonra tüketiciyi"),
            "refactor": (roles, "refactoring dahil rutin paketleri önce Sol"),
            "failure": (ops, "Önce kök nedeni", "Kör tekrar yok"),
            "missing telemetry": (log, "Eksik telemetride güvenli işe devam"),
            "quota": (ops, "izin veya kota", "ücretli fallback"),
            "runtime": (log, "--expect", "turn_context", "Eşleşmezse kabul etme"),
            "retained": (log, "--ownership", "--delegation", "critical_decision",
                         "--parallel", "--depends"),
        }
        for name, (doc, *clauses) in cases.items():
            with self.subTest(name=name):
                for clause in clauses:
                    self.assertIn(clause, doc)
