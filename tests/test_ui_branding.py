import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class UIBrandingTests(unittest.TestCase):
    def test_preserved_branding_remains_in_source(self):
        source = (ROOT / "Haribol_Book_Distribution.py").read_text(encoding="utf-8")

        self.assertIn("Haribol_Book_Distribution", source)
        self.assertIn("A thoughtful way to track every book shared.", source)
        self.assertIn(
            "Actually producing and distributing books is our most important engagement, ",
            source,
        )
        self.assertIn(
            "(Letter to: Tamala Krsna — Bhaktivedanta Manor 27 July, 1973)",
            source,
        )
        self.assertIn("Hare Krishna Hare Krishna,<br>", source)
        self.assertIn("Rama Rama, Hare Hare", source)
        self.assertTrue((ROOT / "assets" / "Srila_Prabhupada.jpeg").is_file())

    def test_ui_palette_contains_requested_foundation(self):
        source = (ROOT / "Haribol_Book_Distribution.py").read_text(encoding="utf-8")

        self.assertIn("--green-950: #164B38", source)
        self.assertIn("--green-900: #205C46", source)
        self.assertIn("--gold: #D6AD58", source)
        self.assertIn("--off-white: #F7F8F5", source)


if __name__ == "__main__":
    unittest.main()
