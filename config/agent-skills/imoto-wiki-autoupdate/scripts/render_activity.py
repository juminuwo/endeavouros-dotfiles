"""Print a proposed project page with one repository's activity block updated."""

import argparse
from pathlib import Path
import re
import sys

PREFIX = b"AUTO:IMOTO-WIKI-"
START = re.compile(rb"<!-- AUTO:IMOTO-WIKI-START repo=Imoto-Labs/([A-Za-z0-9_.-]+) -->")
END = b"<!-- AUTO:IMOTO-WIKI-END -->"


def render(original: bytes, repo: str, body: bytes) -> bytes:
    """Preserve all bytes outside the target block, including other repositories' blocks."""
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", repo) or repo in {".", ".."}:
        raise ValueError("Expected a repository slug")
    if not body.strip() or PREFIX in body:
        raise ValueError("Supply a nonempty activity body without markers")

    lines = original.splitlines(keepends=True)
    blocks = {}
    current = None
    for index, line in enumerate(lines):
        if PREFIX not in line:
            continue
        marker = line.rstrip(b"\r\n")
        start = START.fullmatch(marker)
        if start:
            slug = start[1].decode("ascii").lower()
            if current is not None or slug in blocks:
                raise ValueError(f"Nested or duplicate block on line {index + 1}")
            current = (slug, index)
        elif marker == END and current is not None:
            slug, first = current
            blocks[slug] = (first, index)
            current = None
        else:
            raise ValueError(f"Malformed or unmatched marker on line {index + 1}")
    if current:
        raise ValueError("Unclosed activity block")

    span = blocks.get(repo.lower())
    source = lines[span[0]] if span else original
    newline_match = re.search(rb"\r\n|\n|\r", source)
    newline = newline_match[0] if newline_match else b"\n"
    content = newline.join(body.splitlines()) + newline
    if span:
        first, last = span
        return b"".join(lines[:first + 1]) + content + b"".join(lines[last:])

    separator = b"" if not original or original.endswith(newline * 2) else newline
    if original and not original.endswith((b"\n", b"\r")):
        separator += newline
    opener = f"<!-- AUTO:IMOTO-WIKI-START repo=Imoto-Labs/{repo} -->".encode("ascii")
    return original + separator + opener + newline + content + END + newline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("repo", help="Repository slug under Imoto-Labs")
    parser.add_argument("body", type=Path, help="Markdown activity body without markers")
    args = parser.parse_args()
    try:
        proposed = render(args.original.read_bytes(), args.repo, args.body.read_bytes())
    except (OSError, ValueError) as error:
        parser.exit(1, f"Activity proposal failed: {error}\n")
    sys.stdout.buffer.write(proposed)


if __name__ == "__main__":
    main()
