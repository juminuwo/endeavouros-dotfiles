"""Run the mirror entry point with a private command path and simulated mounts."""

import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "config/host/sync-drives.sh"


class DriveSyncTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.bin = self.root / "commands"
        self.bin.mkdir()
        self.main = self.root / "Main drive"
        self.backup = self.root / "Backup drive"
        self.log = self.root / "sync.log"

        for mount, uuid in ((self.main, "source-uuid"), (self.backup, "backup-uuid")):
            mount.mkdir()
            (mount / "book").touch()
            (mount / ".mounted-uuid").write_text(uuid + "\n")

        # The deployed script takes its settings from this configuration block.
        # Change the fixture copy exactly as an operator configures a new host.
        settings = {
            "MAIN_UUID": "source-uuid",
            "BACKUP_UUID": "backup-uuid",
            "MAIN_MOUNT": str(self.main),
            "BACKUP_MOUNT": str(self.backup),
            "LOG_FILE": str(self.log),
            "MOUNT_USER": "test",
        }
        code = SCRIPT.read_text()
        for name, value in settings.items():
            code, count = re.subn(rf"^{name}=.*$", f"{name}={shlex.quote(value)}", code, flags=re.M)
            self.assertEqual(count, 1, name)
        self.script = self.root / "sync-drives.sh"
        self.script.write_text(code)

        # Only these harmless utilities can run outside the stubs.
        for command in ("cat", "date", "dirname", "ls", "mkdir", "tee", "whoami"):
            (self.bin / command).symlink_to(shutil.which(command))
        self.stub("sudo", 'exec "$@"')
        self.stub("id", "echo 1000")
        self.stub("findmnt", '''
case "$*" in
    "--noheadings --raw --output UUID --mountpoint "*)
        [ -f "$6/.mounted-uuid" ] || exit 1
        cat "$6/.mounted-uuid" ;;
    "--noheadings --source "*)
        [ "$3" = "${MOUNTED_ELSEWHERE:-}" ] ;;
    *) exit 2 ;;
esac
''')
        self.stub("blkid", '[ "$1" = -U ] && echo "/fake/$2"')
        self.stub("mount", '''
echo "$*" >> "$FIXTURE/mount-calls"
printf '%s\n' "${MOUNT_RESULT:-${3##*/}}" > "$4/.mounted-uuid"
''')
        self.stub("rsync", '''
printf '%s\n' "$@" > "$FIXTURE/rsync-args"
echo "simulated rsync output"
exit "${RSYNC_STATUS:-0}"
''')

    def stub(self, name, body):
        target = self.bin / name
        target.write_text("#!/bin/sh\n" + body + "\n")
        target.chmod(0o755)

    def sync(self, **env):
        return subprocess.run(
            ["/bin/bash", str(self.script)],
            env={"PATH": str(self.bin), "FIXTURE": str(self.root), **env},
            capture_output=True, text=True, timeout=5,
        )

    def assert_refused(self, result):
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("ERROR:", self.log.read_text())
        self.assertNotIn("Completed Successfully", self.log.read_text())
        self.assertFalse((self.root / "rsync-args").exists())

    def test_exact_mounted_pair_succeeds(self):
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        args = (self.root / "rsync-args").read_text().splitlines()
        self.assertIn("--delete", args)
        self.assertEqual(args[-2:], [str(self.main) + "/", str(self.backup) + "/"])
        self.assertFalse((self.root / "mount-calls").exists())

    def test_wrong_uuid_at_backup_refuses_before_mount_or_rsync(self):
        (self.backup / ".mounted-uuid").write_text("someone-elses-drive\n")
        self.assert_refused(self.sync())
        self.assertFalse((self.root / "mount-calls").exists())

    def test_expected_source_mounted_elsewhere_refuses(self):
        (self.main / ".mounted-uuid").unlink()
        self.assert_refused(self.sync(MOUNTED_ELSEWHERE="/fake/source-uuid"))
        self.assertFalse((self.root / "mount-calls").exists())

    def test_mount_result_is_rechecked(self):
        (self.backup / ".mounted-uuid").unlink()
        self.assert_refused(self.sync(MOUNT_RESULT="unexpected-drive"))
        self.assertTrue((self.root / "mount-calls").exists())

    def test_newly_mounted_pair_succeeds(self):
        for path in (self.main, self.backup):
            (path / ".mounted-uuid").unlink()
        result = self.sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len((self.root / "mount-calls").read_text().splitlines()), 2)

    def test_rsync_failure_survives_successful_logging(self):
        result = self.sync(RSYNC_STATUS="23")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("simulated rsync output", self.log.read_text())
        self.assertIn("ERROR: Sync failed", self.log.read_text())
        self.assertNotIn("Completed Successfully", self.log.read_text())
