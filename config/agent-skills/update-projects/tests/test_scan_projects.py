from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/scan_projects.py"
spec = importlib.util.spec_from_file_location("scan_projects", SCRIPT)
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)
NOW = datetime(2026, 1, 15, tzinfo=timezone.utc)


class ProjectScanTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "first checkout"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")

    def git(self, *args, date="2026-01-01T00:00:00+00:00"):
        return subprocess.check_output(
            ["git", "-C", str(self.repo), "-c", "user.name=Fixture", "-c",
             "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false", *args],
            env={**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date},
        )

    def test_empty_missing_and_corrupt_checkouts(self):
        broken = self.root / "broken"
        broken.mkdir()
        (broken / ".git").write_text("gitdir: nowhere\n")
        result = subprocess.run([SCRIPT, self.root, "--expect", "gone", "--expect", "broken"],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1)
        report = json.loads(result.stdout)
        self.assertEqual(report["missing"], ["gone"])
        self.assertIn("broken", report["errors"])
        project, = report["projects"]
        self.assertEqual(project["branch"], "main")
        self.assertIsNone(project["commit"])
        self.assertEqual(project["status"], "No commits")
        self.assertFalse(project["dirty"])
        self.assertEqual(report["recent_first"], [])

    def test_changes_dates_and_linked_detached_checkout(self):
        (self.repo / "old name").write_text("one")
        self.git("add", ".")
        self.git("commit", "-qm", "old", date="2026-01-01T00:59:59+01:00")
        detached = self.root / "another checkout"
        self.git("worktree", "add", "-q", "--detach", str(detached))
        self.git("commit", "-qm", "at boundary", "--allow-empty", date="2026-01-01T01:00:00+01:00")
        self.git("mv", "old name", "renamed")
        (self.repo / "renamed").write_text("two")
        (self.repo / "new\nname").touch()
        index = self.repo / ".git/index"
        before = (index.read_bytes(), index.stat().st_mtime_ns)
        report = scanner.scan(self.root, [], [], NOW)
        self.assertEqual(before, (index.read_bytes(), index.stat().st_mtime_ns))
        self.assertEqual(report["errors"], {})
        self.assertEqual(report["recent_first"], [self.repo.name, detached.name])
        old, current = report["projects"]
        self.assertTrue(old["detached"])
        self.assertIsNone(old["branch"])
        self.assertFalse(old["dirty"])
        self.assertEqual(old["status"], "Paused")
        self.assertEqual(current["status"], "Active")
        self.assertEqual(current["commit"]["subject"], "at boundary")
        self.assertEqual(current["changes"], {"staged": ["renamed"], "unstaged": ["renamed"],
                         "untracked": ["new\nname"], "conflicted": []})
        self.assertTrue(current["dirty"])
        report = scanner.scan(self.root, [], [detached.name], NOW)
        self.assertEqual(report["projects"][0]["status"], "Maintenance")

    def test_missing_head_object_is_an_inspection_error(self):
        self.git("commit", "-qm", "lost object", "--allow-empty")
        oid = self.git("rev-parse", "HEAD").decode().strip()
        (self.repo / ".git/objects" / oid[:2] / oid[2:]).unlink()
        report = scanner.scan(self.root, [self.repo.name], [], NOW)
        self.assertIn(self.repo.name, report["errors"])
        self.assertEqual(report["projects"], [])
        self.assertEqual(report["missing"], [])

    def test_missing_root_is_an_error(self):
        result = subprocess.run([SCRIPT, self.root / "absent"], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(result.stdout)
