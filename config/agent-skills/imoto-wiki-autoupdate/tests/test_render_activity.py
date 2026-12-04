from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
from render_activity import END, render


OPEN = b"<!-- AUTO:IMOTO-WIKI-START repo=Imoto-Labs/fleet -->"
OTHER = b"<!-- AUTO:IMOTO-WIKI-START repo=Imoto-Labs/map -->"


class RenderTests(unittest.TestCase):
    def test_replace_preserves_other_blocks_and_handwritten_bytes(self):
        prefix = b"---\ntype: project\n---\n" + OTHER + b"\nmap\n" + END + b"\n\n" + OPEN + b"\r\n"
        suffix = END + b"\r\n\r\nHuman text with trailing spaces  "
        original = prefix + b"old\r\n" + suffix
        result = render(original, "fleet", b"new\nsecond line\n")
        self.assertEqual(result, prefix + b"new\r\nsecond line\r\n" + suffix)
        self.assertEqual(result, render(result, "Fleet", b"new\r\nsecond line\r\n"))

    def test_append_and_repeat(self):
        for original in (b"", b"# Page", b"# Page\n", b"# Page\r\n\r\n",
                         OTHER + b"\nunchanged\n" + END):
            with self.subTest(original=original):
                result = render(original, "fleet", b"update")
                self.assertTrue(result.startswith(original))
                self.assertEqual(result.count(OPEN), 1)
                self.assertEqual(render(result, "fleet", b"update"), result)

    def test_refuse_malformed_or_ambiguous_markers(self):
        for original in (END, OPEN, END + b"\n" + OPEN, b"prefix " + OPEN,
                         OPEN + b"\n" + OTHER + b"\n" + END + b"\n" + END,
                         b"\n".join([OPEN, END, OPEN, END]),
                         b"<!-- AUTO:IMOTO-WIKI-START -->"):
            with self.subTest(original=original), self.assertRaises(ValueError):
                render(original, "fleet", b"replacement")
        with self.assertRaises(ValueError):
            render(b"", "fleet", b"body\n" + END)
        with self.assertRaises(ValueError):
            render(b"", "../fleet", b"body")

    def test_cli_only_proposes_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "A project.md"
            body = Path(tmp) / "body"
            page.write_bytes(b"# Original\n")
            body.write_bytes(b"## Activity\n")
            command = [sys.executable, SCRIPTS / "render_activity.py", page, "fleet", body]
            result = subprocess.run(command, capture_output=True, check=True)
            self.assertIn(OPEN, result.stdout)
            self.assertEqual(page.read_bytes(), b"# Original\n")
            body.write_bytes(OPEN)
            result = subprocess.run(command, capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b"")
