import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/preview_cv.py"


def fixture_pdf(path: Path, pages: int):
    # A tiny, blank, valid PDF with no font or renderer dependency.
    kids = " ".join(f"{index} 0 R" for index in range(3, 3 + pages))
    objects = ["<< /Type /Catalog /Pages 2 0 R >>", f"<< /Type /Pages /Count {pages} /Kids [{kids}] >>"]
    objects.extend(["<< /Type /Page /Parent 2 0 R /MediaBox [0 0 12 12] /Resources << >> >>"] * pages)
    data = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(data))
        data.extend(f"{i} 0 obj\n{obj}\nendobj\n".encode())
    xref = len(data)
    data.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        data.extend(f"{offset:010d} 00000 n \n".encode())
    data.extend(f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    path.write_bytes(data)


class PreviewTests(unittest.TestCase):
    def test_cli_pages_and_private_immutable_versions(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            pdf = home / "A CV.pdf"
            dest = home / "Documents/CVs/Previews/test-role/v001"
            def run(version="v001", job="test-role"):
                return subprocess.run([sys.executable, SCRIPT, pdf, job, version],
                                      capture_output=True, text=True, env={**os.environ, "HOME": temp})
            self.assertNotEqual(run().returncode, 0)
            fixture_pdf(pdf, 10)
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            expected = [dest / f"page-{n:02}.png" for n in range(1, 11)]
            self.assertEqual(result.stdout.splitlines(), [f"[Page {n}](<{p}>)" for n, p in enumerate(expected, 1)])
            self.assertEqual(struct.unpack(">II", expected[0].read_bytes()[16:24]), (50, 50))
            self.assertTrue(all(p.stat().st_mode & 0o777 == 0o600 for p in expected))
            self.assertEqual(dest.stat().st_mode & 0o777, 0o700)
            expected[0].chmod(0o644)  # Older renderer defaults.
            dest.chmod(0o755)
            self.assertEqual(run().stdout, result.stdout)
            self.assertEqual(expected[0].stat().st_mode & 0o777, 0o600)
            self.assertEqual(dest.stat().st_mode & 0o777, 0o700)
            fixture_pdf(pdf, 1)
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(set(dest.iterdir()), set(expected))
            self.assertEqual(run("v002").returncode, 0)
            self.assertNotEqual(run("v003", "../unsafe").returncode, 0)
            pdf.write_bytes(b"broken")
            self.assertNotEqual(run("v003").returncode, 0)
            self.assertFalse((dest.parent / "v003").exists())
