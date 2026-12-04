"""Check the installed skill files against the reviewed upstream snapshot."""
import hashlib
import json
import unittest
from pathlib import Path


SKILLS = Path(__file__).resolve().parents[1] / "config/agent-skills"


class ObsidianVendorTests(unittest.TestCase):
    def test_reviewed_snapshot(self):
        manifest = json.loads((SKILLS / "obsidian-vendor.json").read_text())
        self.assertRegex(manifest["revision"], r"^[0-9a-f]{40}$")
        self.assertEqual(len(manifest["skills"]), 6)
        for skill, expected in manifest["skills"].items():
            with self.subTest(skill=skill):
                root = SKILLS / skill
                self.assertIn("SKILL.md", expected)
                self.assertFalse(root.is_symlink())
                actual = {}
                for path in root.rglob("*"):
                    self.assertFalse(path.is_symlink(), path)
                    if path.is_file():
                        actual[path.relative_to(root).as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
                self.assertEqual(actual, expected)
        license_file = SKILLS / "OBSIDIAN-LICENSE"
        self.assertFalse(license_file.is_symlink())
        self.assertEqual(hashlib.sha256(license_file.read_bytes()).hexdigest(), manifest["license_sha256"])
