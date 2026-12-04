import argparse
import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import imoto_onepager as renderer


class PortraitValidationTests(unittest.TestCase):
    def test_page_orientation(self):
        result = subprocess.CompletedProcess([], 0, stdout="Pilot")
        with tempfile.NamedTemporaryFile() as pdf, patch.object(renderer, "run", return_value=result), \
                patch.object(renderer, "require_command"), contextlib.redirect_stdout(io.StringIO()):
            args = argparse.Namespace(scan_pattern=None, pdfs=[pdf.name])
            for size, rotation, expected in [
                ("595.28 x 841.89 pts (A4)", 0, 0),
                ("841.89 x 595.28 pts (A4)", 0, 1),
                ("595.28 x 841.89 pts (A4)", 90, 1),
            ]:
                with self.subTest(size=size, rotation=rotation):
                    info = f"Pages: 1\nPage size: {size}\nPage rot: {rotation}\n"
                    with patch.object(renderer, "pdfinfo_text", return_value=info):
                        self.assertEqual(renderer.validate(args), expected)
