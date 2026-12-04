"""Create and verify private page previews, then print their Markdown links."""

import argparse
import errno
import filecmp
import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory


def preview(pdf: Path, job_id: str, version: str, root: Path) -> list[Path]:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", job_id) or not re.fullmatch(r"v[0-9]{3,}", version):
        raise ValueError("Expected a job ID and a version such as v001")
    pdf = pdf.resolve(strict=True)
    env = {**os.environ, "LC_ALL": "C"}
    info = subprocess.check_output(["pdfinfo", pdf], text=True, env=env)
    count = re.search(r"^Pages:\s+([1-9][0-9]*)$", info, flags=re.MULTILINE)
    if count is None:
        raise ValueError("Missing PDF page count")

    job = root / job_id
    dest = job / version
    for directory in (root, job, dest):
        if directory.is_symlink():
            raise ValueError(f"Preview directory is a symlink: {directory}")
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    job.mkdir(mode=0o700, exist_ok=True)
    with TemporaryDirectory(dir=job) as tmp:
        # Rename the complete directory in one operation; readers never see a partial delivery.
        stage = Path(tmp) / version
        stage.mkdir(mode=0o700)
        subprocess.run(["pdftoppm", "-r", "300", "-png", pdf, stage / "page"], check=True)
        pages = sorted(stage.glob("page-*.png"), key=lambda p: int(p.stem.split("-")[1]))
        if [int(p.stem.split("-")[1]) for p in pages] != list(range(1, int(count[1]) + 1)):
            raise ValueError("Rendered page numbers differ from PDF page count")
        decoder = shutil.which("magick") or "convert"  # ImageMagick 7 or 6
        for page in pages:
            subprocess.run([decoder, "-regard-warnings", page, "null:"], check=True)
            page.chmod(0o600)
        try:
            stage.rename(dest)
        except OSError as error:
            if error.errno not in {errno.EEXIST, errno.ENOTEMPTY}:
                raise
            if set(p.name for p in dest.iterdir()) != {p.name for p in pages} or any(
                (dest / p.name).is_symlink() or not filecmp.cmp(p, dest / p.name, shallow=False) for p in pages
            ):
                raise ValueError(f"Existing previews differ at {dest}; use a new CV version") from error
            dest.chmod(0o700)
            for page in pages:
                (dest / page.name).chmod(0o600)
        return [dest / p.name for p in pages]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("job_id")
    parser.add_argument("version")
    args = parser.parse_args()
    try:
        pages = preview(args.pdf, args.job_id, args.version, Path.home() / "Documents/CVs/Previews")
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"CV preview failed: {error}\n")
    for number, path in enumerate(pages, 1):
        print(f"[Page {number}](<{path}>)")


if __name__ == "__main__":
    main()
