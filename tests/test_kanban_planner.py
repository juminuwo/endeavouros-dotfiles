import subprocess
import sys
import tomllib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "config/agent-agents"))
from resolve_scratchpad import resolve


class PlannerTests(unittest.TestCase):
    def test_agent_formats_agree(self):
        markdown = (ROOT / "config/agent-agents/kanban-planner.md").read_text()
        meta, body = markdown.removeprefix("---\n").split("\n---\n", 1)
        claude = dict(row.split(": ", 1) for row in meta.splitlines())
        with (ROOT / "config/codex-agents/kanban-planner.toml").open("rb") as file:
            codex = tomllib.load(file)
        self.assertEqual(claude["name"], codex["name"])
        self.assertEqual(claude["description"], codex["description"])
        self.assertEqual(body.strip(), codex["developer_instructions"].strip())
        self.assertEqual(codex["sandbox_mode"], "read-only")
        self.assertEqual(set(claude["tools"].split(", ")), {"Read", "Glob", "Grep", "Bash", "WebFetch"})

    def test_resolve_local_checkout(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "fleet"
            url = "https://github.com/Imoto-Labs/fleet/blob/main/"
            self.assertIsNone(resolve(url + "missing.md", root))
            subprocess.run(["git", "init", "-qb", "main", repo], check=True)
            def run(*args):
                subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True)
            run("remote", "add", "origin", "git@github.com:Imoto-Labs/fleet.git")
            note = repo / "Plan #1.md"
            note.write_text("notes")
            run("-c", "user.email=t@example.invalid", "-c", "user.name=test",
                "-c", "commit.gpgsign=false", "commit", "-qm", "init", "--allow-empty")
            self.assertEqual(resolve(url + "Plan%20%231.md#section", root), note)
            self.assertIsNone(resolve(url.replace("Imoto-Labs", "other") + "Plan%20%231.md", root))
            self.assertIsNone(resolve(url + "gone.md", root))
            with self.assertRaises(ValueError):
                resolve(url + "%2e%2e/file", root)
            (repo / "outside").symlink_to(root)
            with self.assertRaises(ValueError):
                resolve(url + "outside/file", root)

            # A branch named feature and a tag named feature/one are both legal.
            run("branch", "feature")
            run("tag", "feature/one")
            feature_url = url.replace("/main/", "/feature/one/")
            self.assertEqual(resolve(feature_url + "Plan%20%231.md", root), note)
            (repo / "one").mkdir()
            (repo / "one" / note.name).touch()
            with self.assertRaisesRegex(ValueError, "Ambiguous"):
                resolve(feature_url + "Plan%20%231.md", root)
