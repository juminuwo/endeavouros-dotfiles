import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/vault_window.py"
spec = importlib.util.spec_from_file_location("vault_window", SCRIPT)
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)


def window(title, number=10, kind="normal", app_class="md.obsidian.Obsidian"):
    return {
        "window": number,
        "name": title,
        "window_properties": {"class": app_class},
        "window_type": kind,
    }


class WindowTests(unittest.TestCase):
    def test_exact_vault_and_normal_window(self):
        title = "Road - map - Work - Obsidian 1.15.1"
        tree = {"floating_nodes": [window(title)], "nodes": [
            window("Road - Coursework - Obsidian"),
            window("Settings - Work - Obsidian"),
            window(title, kind="dialog"),
            window(title, app_class="Chromium"),
        ]}
        self.assertEqual(app.find_window(tree, "Work"), "10")

    def test_missing_and_ambiguous(self):
        title = "Road - Work - Obsidian"
        for nodes in ([], [window(title), window(title, 11)]):
            with self.assertRaises(ValueError):
                app.find_window({"nodes": nodes}, "Work")

    def test_full_relative_path_disambiguates_names_and_stays_in_vault(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            vault = root / "Work"
            vault.mkdir()
            note = vault / "Road.md"
            note.touch()
            self.assertEqual(app.note_path(vault, Path(note.name)), Path(note.name))
            (vault / "archive").mkdir()
            (vault / "archive" / note.name).touch()
            outside = root / "private.md"
            outside.touch()
            (vault / "alias.md").symlink_to(outside)
            self.assertEqual(app.note_path(vault, Path("archive/Road.md")), Path("archive/Road.md"))
            for invalid in (Path("../private.md"), Path("alias.md"), outside):
                with self.assertRaises(ValueError):
                    app.note_path(vault, invalid)

    def desktop(self, title="Road - Work - Obsidian", focused=("10",) * 4):
        focus = iter(focused)
        titles = iter(["Old - Work - Obsidian"] * 4 + [title])

        def reply(*args):
            if args[0] == "i3-msg":
                return json.dumps([{"success": True}])
            if args[1] == "getactivewindow":
                return next(focus)
            if args[1] == "getwindowname":
                return next(titles)
            return ""

        return Mock(side_effect=reply)

    def test_focus_change_stops_before_next_input(self):
        for index in range(3):
            command = self.desktop(focused=["10"] * index + ["99"])
            with self.assertRaisesRegex(ValueError, "lost focus"):
                app.open_note("10", "Work", Path("folder/Road.md"), command, lambda t: None)
            inputs = [args for args, _ in command.call_args_list if args[1] in {"type", "key"}]
            self.assertEqual(len(inputs), index)

    def test_verify_title_after_new_tab(self):
        for title, succeeds in [
            ("Road - Work - Obsidian", True),
            ("Old - Work - Obsidian", False),
            ("Road - Coursework - Obsidian", False),
        ]:
            command = self.desktop(title)
            if succeeds:
                self.assertEqual(app.open_note("10", "Work", Path("folder/Road.md"), command, lambda t: None), title)
                command.assert_any_call("xdotool", "type", "--clearmodifiers", "--", "folder/Road")
                command.assert_any_call("xdotool", "key", "--clearmodifiers", "ctrl+Return")
            else:
                with self.assertRaisesRegex(ValueError, "Could not confirm"):
                    app.open_note("10", "Work", Path("folder/Road.md"), command, lambda t: None)
