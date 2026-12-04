import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/kitty_preflight.py"
spec = importlib.util.spec_from_file_location("kitty_preflight", SCRIPT)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


def os_window(oid, tabs):
    return {"id": oid, "tabs": [
        {"id": tid, "windows": [{"id": wid} for wid in windows]}
        for tid, windows in tabs
    ]}


class KittyPreflight(unittest.TestCase):
    def test_disk_both_thresholds_and_larger_overrides(self):
        for total, free, reserve in [(99, 9, 1), (120, 11, 10), (100, 15, 20)]:
            with self.assertRaises(ValueError):
                app.check_disk(total * app.GIB, free * app.GIB, reserve)
        app.check_disk(100 * app.GIB, 10 * app.GIB, 10)

    def test_selection_uses_window_ids(self):
        inventory = [os_window(3, [(1, [8])]), os_window(4, [(8, [2]), (7, [9])])]
        self.assertEqual(app.locate(inventory, 8), (3, 1))
        app.verify(inventory, 2, 4, 9)

    def test_stale_coordinator_disagrees_with_calling_window(self):
        inventory = [os_window(1, [(2, [3, 4])])]
        inventory[0]["tabs"][0]["windows"][0]["is_self"] = True
        app.check_caller(inventory, 3)
        with self.assertRaises(ValueError):
            app.check_caller(inventory, 4)

    def test_missing_duplicate_moved_wrong_os_and_shared_tab(self):
        inventory = [os_window(1, [(2, [3, 4])]), os_window(7, [(6, [5])])]
        for child, old_os in [(4, 1), (5, 1), (5, 7), (99, 1)]:
            with self.subTest(child=child, old_os=old_os), self.assertRaises(ValueError):
                app.verify(inventory, 3, old_os, child)
        with self.assertRaises(ValueError):
            app.locate(inventory + inventory, 3)
        with self.assertRaises(ValueError):
            app.locate(inventory, -1)

    def test_cli_queries_only_requested_endpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            fake = Path(temp) / "kitty"
            fake.write_text('#!/bin/sh\n[ "$*" = "@ ls --to unix:fixture" ] || exit 2\ncat "$INVENTORY"\n')
            fake.chmod(0o755)
            inventory = Path(temp) / "inventory.json"
            inventory.write_text(json.dumps([os_window(20, [(2, [8]), (3, [9])])]))
            env = dict(os.environ, PATH=temp + ":" + os.defpath, INVENTORY=str(inventory),
                       KITTY_WINDOW_ID="8", KITTY_LISTEN_ON="unix:fixture")
            subprocess.run([SCRIPT, "after", "20", "9"], env=env, check=True)
            bad = subprocess.run([SCRIPT, "after", "21", "9"], env=env, capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
