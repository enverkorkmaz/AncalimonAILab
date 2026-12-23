import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from brain_view import PREVIEW_LIMIT


SCRIPT = Path(__file__).with_name("brain_view.py")


def note(content):
    return {"source": "sentetik/örnek.md", "exists": True,
            "sha256": hashlib.sha256(content.encode("utf-8")).hexdigest(),
            "content": content}


def invoke(payload, *args):
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPT), *args],
        input=payload.encode("utf-8"), capture_output=True, check=False,
    )


class BrainViewTest(unittest.TestCase):
    def view(self, content, *args):
        result = invoke(json.dumps(note(content), ensure_ascii=False), *args)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8"))
        self.assertEqual(result.stderr, b"")
        return result.stdout.decode("utf-8")

    def test_default_unicode_and_heading_index(self):
        first = "## Güncel karar\nTürkçe ğüşİı 🚀\n### Ayrıntı\nTam gövde\n"
        content = "# Örnek proje\nÖnsöz\n" + first + "## Geçmiş\nGizli olmayan örnek tarihçe"
        output = self.view(content)
        self.assertIn("Kaynak: sentetik/örnek.md", output)
        self.assertIn(note(content)["sha256"], output)
        self.assertIn("Proje başlığı: Örnek proje", output)
        self.assertIn("1. Güncel karar\n2. Geçmiş", output)
        self.assertIn(first, output)
        self.assertNotIn("Gizli olmayan örnek tarihçe", output)
        self.assertIn("--section N", output)
        self.assertIn("--full", output)

    def test_full_and_section_preserve_text(self):
        first = "## Güncel\r\n  İçerik\r\n\r\n"
        second = "## İkinci\r\nSon 🚀"
        content = "# Başlık\r\n" + first + second
        self.assertEqual(self.view(content, "--full"), content)
        self.assertEqual(self.view(content, "--section", "1"), first)
        self.assertEqual(self.view(content, "--section", "2"), second)

    def test_large_first_section_and_full_access(self):
        first = "## Güncel\n" + "ş" * (PREVIEW_LIMIT * 3) + "SON\n"
        content = "# Proje\n" + first + "## Sonraki\nÖrnek\n"
        output = self.view(content)
        self.assertIn("Uyarı:", output)
        self.assertIn("İlk bölüm büyük", output)
        self.assertIn("--section N", output)
        self.assertIn("--full", output)
        self.assertNotIn("ş" * 20, output)
        self.assertEqual(self.view(content, "--section", "1"), first)
        self.assertEqual(self.view(content, "--full"), content)

    def test_boundary_and_large_later_section(self):
        heading = "## Güncel\n"
        exact = heading + "ı" * (PREVIEW_LIMIT - len(heading))
        self.assertIn(exact, self.view(exact))
        self.assertNotIn(exact, self.view(exact + "ı"))
        first = heading + "Tam küçük bölüm\n"
        content = "# Proje\n" + first + "## Daha sonra\n" + "x" * PREVIEW_LIMIT
        output = self.view(content)
        self.assertIn(first, output)
        self.assertIn("Uyarı:", output)
        self.assertIn("--full", output)

    def test_headless_empty_and_fenced(self):
        for content in ("", "Başlıksız metin", "x" * (PREVIEW_LIMIT + 1), "# Yalnız proje\n"):
            with self.subTest(length=len(content)):
                output = self.view(content)
                self.assertIn("Uyarı:", output)
                self.assertIn("--full", output)
                self.assertEqual(self.view(content, "--full"), content)
        first = "## Gerçek\n```md\n## Sahte\n```\n~~~\n## Sahte 2\n~~~\n"
        content = "# Proje\n" + first + "## Son ##\nSon"
        self.assertIn("1. Gerçek\n2. Son", self.view(content))
        self.assertEqual(self.view(content, "--section", "1"), first)

    def test_long_index_warns_and_preserves_numbering(self):
        content = "# Lab\n" + "## karar\nx\n" * 3000
        output = self.view(content)
        self.assertIn("dizinde gösterilmedi", output)
        self.assertLess(len(output), len(content))
        self.assertEqual(self.view(content, "--section", "3000"), "## karar\nx\n")

    def test_missing_note(self):
        payload = {"source": "sentetik/yok.md", "exists": False,
                   "sha256": None, "content": None}
        result = invoke(json.dumps(payload))
        self.assertEqual(result.returncode, 1)
        self.assertIn("Not bulunamadı", result.stderr.decode("utf-8"))
        self.assertEqual(result.stdout, b"")

    def test_invalid_inputs_and_section_numbers(self):
        valid = note("## Bölüm\nMetin")
        invalid = ["", "{", "[]", "{}", json.dumps({**valid, "exists": 1}),
                   json.dumps({**valid, "content": None}),
                   json.dumps({**valid, "sha256": "abc"}),
                   json.dumps({**valid, "source": ""})]
        for payload in invalid:
            with self.subTest(payload=payload):
                result = invoke(payload)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Hata:", result.stderr.decode("utf-8"))
                self.assertEqual(result.stdout, b"")
        for args in (("--section", "0"), ("--section", "-1"), ("--section", "2"),
                     ("--section", "x"), ("--section", "1", "--full")):
            with self.subTest(args=args):
                result = invoke(json.dumps(valid), *args)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Hata:", result.stderr.decode("utf-8"))


if __name__ == "__main__":
    unittest.main()
