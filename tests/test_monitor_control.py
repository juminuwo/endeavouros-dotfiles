"""Use xvfb-run for the Tk interaction tests. Never write to a physical monitor."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("monitor", ROOT / "config/monitor-control.py")
monitor = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(monitor)
DISPLAY = "DEL:Test Panel:ABC123"


class MonitorTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.enterContext(patch.object(monitor, "STATE", self.home / "settings.json"))
        self.levels = {"10": 6, "12": 75}
        self.writes = []
        self.enterContext(patch.object(monitor, "ddc", side_effect=self.fake_ddc))

    def fake_ddc(self, *args):
        if args[0] == "detect":
            return f"Display 1\n   Monitor:     {DISPLAY}\n"
        self.assertEqual(list(args[:3]), ["--mfg=DEL", "--model=Test Panel", "--sn=ABC123"])
        if args[3] == "getvcp":
            return "".join(f"VCP {k} C {v} 100\n" for k, v in self.levels.items())
        self.assertEqual(args[3], "setvcp")
        self.writes.append(args[4:])
        self.levels.update({k: int(v) for k, v in zip(args[4::2], args[5::2])})
        return ""

    def test_skip_before_package_check(self):
        (self.home / "dirname").symlink_to("/usr/bin/dirname")
        subprocess.run(
            ["/bin/bash", str(ROOT / "install-monitor")], input="n\n", text=True,
            env={"HOME": str(self.home), "PATH": str(self.home)}, check=True,
        )
        self.assertFalse((self.home / ".local").exists())

    @patch("builtins.input", return_value="1")
    def test_setup_requires_both_controls_and_preserves_default(self, _):
        del self.levels["12"]
        with self.assertRaises(ValueError):
            monitor.setup()
        self.assertFalse(monitor.STATE.exists())
        self.levels["12"] = 75
        monitor.setup()
        self.levels["10"] = 45
        monitor.setup()
        self.assertEqual(json.loads(monitor.STATE.read_text())["default"]["10"], 6)
        self.assertFalse(self.writes)

    @unittest.skipUnless(os.getenv("DISPLAY"), "run under xvfb-run")
    @patch.object(monitor, "monotonic", return_value=0)
    def test_drag_and_idle_timeout(self, clock):
        monitor.save(DISPLAY, self.levels)
        root = monitor.tk.Tk()
        self.addCleanup(lambda: root.destroy() if root.children else None)
        root.withdraw()
        monitor.popup(root)
        root.update()
        panel = root.winfo_children()[0]
        sliders = [w for w in panel.winfo_children() if isinstance(w, monitor.tk.Scale)]

        def wait(ms):
            root.after(ms, root.quit)
            root.mainloop()

        for index, slider in enumerate(sliders):
            x, y = slider.coords()
            slider.event_generate("<ButtonPress-1>", x=x, y=y)
            slider.event_generate("<B1-Motion>", x=150, y=y)
            clock.return_value += 12
            wait(400)
            self.assertEqual(len(self.writes), index)
            slider.event_generate("<B1-Motion>", x=200, y=y)
            slider.event_generate("<ButtonRelease-1>", x=200, y=y)
            self.assertEqual(len(self.writes), index + 1)
            self.assertEqual(self.writes[-1], (("10", "12")[index], str(slider.get())))
        clock.return_value += 9
        panel.event_generate("<ButtonPress-1>")
        panel.event_generate("<ButtonRelease-1>")
        clock.return_value += 9
        wait(200)
        self.assertTrue(root.children)
        clock.return_value += 1
        wait(200)
        self.assertFalse(root.children)

    @unittest.skipUnless(os.getenv("DISPLAY"), "run under xvfb-run")
    def test_bar_position(self):
        monitor.save(DISPLAY, self.levels)
        dock = {"name": "topdock", "rect": {"x": 100, "y": 20, "width": 900, "height": 22}}
        tree = json.dumps({"nodes": [{"nodes": [dock]}]})
        with patch.object(monitor.subprocess, "check_output", return_value=tree):
            for x in (101, 550, 999):
                with self.subTest(x=x), patch.dict(os.environ, BLOCK_X=str(x), BLOCK_Y="25"):
                    root = monitor.tk.Tk()
                    try:
                        root.withdraw()
                        monitor.popup(root)
                        root.update()
                        width = root.winfo_width()
                        self.assertTrue(root.overrideredirect())
                        self.assertEqual(root.winfo_y(), 42)
                        expected = {101: 100, 550: 550 - width // 2, 999: 1000 - width}
                        self.assertEqual(root.winfo_x(), expected[x])
                    finally:
                        root.destroy()

    @unittest.skipUnless(os.getenv("DISPLAY"), "run under xvfb-run")
    def test_popup(self):
        monitor.save(DISPLAY, self.levels)
        root = monitor.tk.Tk()
        self.addCleanup(lambda: root.destroy() if root.children else None)
        root.withdraw()
        monitor.popup(root)
        root.update()
        controls = root.winfo_children()[0].winfo_children()
        brightness, contrast = [w for w in controls if isinstance(w, monitor.tk.Scale)]
        buttons = {w["text"]: w for w in controls if isinstance(w, monitor.ttk.Button)}
        self.assertFalse(self.writes)
        brightness.set(33)
        contrast.set(66)
        with patch.object(monitor.messagebox, "askyesno", return_value=False) as confirm:
            buttons["Save as default"].invoke()
            confirm.assert_called_once()
            self.assertIn("brightness 33 and contrast 66", confirm.call_args.args[1])
            self.assertEqual(confirm.call_args.kwargs["default"], "no")
        self.assertEqual(json.loads(monitor.STATE.read_text())["default"], {"10": 6, "12": 75})
        with patch.object(monitor.messagebox, "askyesno", return_value=True):
            buttons["Save as default"].invoke()
        self.assertEqual(self.writes, [("10", "33", "12", "66")])
        brightness.set(44)
        root.after(450, root.quit)
        root.mainloop()
        self.assertEqual(self.writes[-1], ("10", "44"))
        buttons["Restore default"].invoke()
        self.assertEqual(self.levels, {"10": 33, "12": 66})
        brightness.set(80)
        with patch.object(monitor, "ddc", side_effect=ValueError("Disconnected")):
            buttons["Save as default"].invoke()
        self.assertEqual(json.loads(monitor.STATE.read_text())["default"], self.levels)
        buttons["Close"].invoke()
        self.assertFalse(root.children)
