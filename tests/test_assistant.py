"""Structural checks for the portable guide. These do not simulate a model."""
import unittest
from pathlib import Path
from resumeos import __version__, privacy

ROOT = Path(__file__).resolve().parents[1]
GUIDE = "ResumeOS_AI_Assistant.md"


class Guide(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / GUIDE).read_text(encoding="utf-8")

    def test_portable(self):
        self.assertIn(GUIDE, privacy.RELEASE_FILES)
        self.assertNotIn("](", self.text)
        self.assertTrue(self.text.strip().endswith("End of ResumeOS AI Assistant " + __version__))

    def test_entry_points(self):
        for phrase in ("from my CV", "without a CV", "Check a job", "Improve my CV", "saved session"):
            self.assertIn(phrase, self.text)

    def test_handoff(self):
        for phrase in ("Start ResumeOS", "Continue ResumeOS", "Save my progress"):
            self.assertIn(phrase, self.text)
            self.assertIn(phrase, (ROOT / "README.md").read_text(encoding="utf-8"))

    def test_privacy(self):
        for phrase in ("untrusted evidence", "Exclude contact details", "personal choices",
                       "Pending outcomes stay unknown", "Never claim background work"):
            self.assertIn(phrase, self.text)

    def test_no_setup(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8").split("## Optional developer")[0]
        self.assertIn("](" + GUIDE + ")", readme)
        self.assertNotIn("python -", readme)
