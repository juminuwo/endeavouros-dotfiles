from datetime import date
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

import yaml


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/render_entry.py"


class EntryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.vault = Path(tmp.name)
        self.existing = self.vault / "Runtime.md"
        self.existing.write_text("preserve this existing entry")
        self.data = {
            "category": "Dev: tools #1", "what": "Origin.", "how": "Mechanism.",
            "relevance": "Rationale.", "links": [
                {"label": "[Docs]", "url": "https://docs.example/v(2)"},
                {"label": "Repository", "url": "https://git.example/org/tool"},
                {"label": "Paper", "url": "https://example/paper"},
            ],
        }

    def render(self):
        return subprocess.run(
            [SCRIPT, "--technologies-dir", self.vault], input=json.dumps(self.data),
            cwd=self.vault, env={**os.environ, "HOME": str(self.vault)},
            capture_output=True, text=True,
        )

    def test_new_note_is_stdout_only_with_yaml_defaults(self):
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        start, frontmatter, body = result.stdout.split("---\n", 2)
        self.assertEqual(start, "")
        self.assertEqual(yaml.safe_load(frontmatter), {
            "category": self.data["category"], "status": "watching",
            "updated": date.today(), "projects": [],
        })
        self.assertTrue(body.startswith("\n#reference\n"))
        self.assertIn("## Why It's Interesting", body)
        self.assertNotIn("## See Also", body)
        self.assertIn(r"[\[Docs\]](https://docs.example/v%282%29)", body)
        self.assertEqual(set(self.vault.iterdir()), {self.existing})
        self.assertEqual(self.existing.read_text(), "preserve this existing entry")

    def test_using_a_project_and_verified_related_note(self):
        self.data.update(status="using", projects=['ML: "pilot"'], related=["Runtime"])
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(yaml.safe_load(result.stdout.split("---\n")[1])["projects"], self.data["projects"])
        self.assertIn("## How We Use It", result.stdout)
        self.assertIn("## See Also\n\n- [[Runtime]]", result.stdout)
        self.assertEqual(self.existing.read_text(), "preserve this existing entry")
        self.assertEqual(set(self.vault.iterdir()), {self.existing})

    def test_invalid_input_produces_no_partial_output_or_files(self):
        for change in ({"related": ["Missing"]}, {"links": []}, {"what": ""}):
            with self.subTest(change=change):
                original = self.data.copy()
                self.data.update(change)
                result = self.render()
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(result.stdout, "")
                self.assertEqual(set(self.vault.iterdir()), {self.existing})
                self.assertEqual(self.existing.read_text(), "preserve this existing entry")
                self.data = original
