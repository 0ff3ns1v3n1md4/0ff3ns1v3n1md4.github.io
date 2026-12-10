"""Regression checks for the repository's agent development contract."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class AgentContractTests(unittest.TestCase):
    def test_contract_exists_and_has_required_sections(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        for heading in ("Scope", "Issue lifecycle", "Branch naming", "Test-driven development",
                        "CI quality gates", "Pull requests and human review",
                        "Security and research boundaries", "Definition of done"):
            self.assertIn("## " + heading, text)
        for rule in ("<type>/<issue-number>-<slug>", "Refs #", "Draft",
                     "latest commit", "manual", "red", "green", "refactor"):
            self.assertIn(rule, text)
        self.assertEqual(len(re.findall(r"^\s*```", text, re.M)) % 2, 0)

    def test_pr_template_has_review_gates(self):
        text = (ROOT / ".github/pull_request_template.md").read_text(encoding="utf-8")
        for heading in ("Issue", "Changes", "Test evidence", "CI and build",
                        "Security and dependencies", "Owner review"):
            self.assertIn("## " + heading, text)
        for marker in ("Refs #", "Draft", "latest commit", "manual merge"):
            self.assertIn(marker, text)
        self.assertGreaterEqual(text.count("- [ ]"), 6)
        self.assertNotRegex(text, r"(?im)^\s*(close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s+#\d+")


if __name__ == "__main__":
    unittest.main()
