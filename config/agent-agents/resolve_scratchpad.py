"""Print the local file for a GitHub blob link. Exit 1 when it is unavailable."""

import argparse
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit


def git(repo: Path, *args: str) -> list[str]:
    result = subprocess.run(["git", "-C", repo, *args], text=True, capture_output=True)
    return result.stdout.splitlines() if result.returncode == 0 else []


def resolve(url: str, root: Path) -> Path | None:
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc.lower() != "github.com":
        return None
    parts = unquote(parsed.path, errors="strict").removeprefix("/").split("/")
    if len(parts) < 5 or parts[2] != "blob":
        return None
    if any(part in {"", ".", "..", ".git"} or not part.isprintable() for part in parts):
        raise ValueError("Invalid repository path")
    owner, name, _, *tail = parts
    repo = (root / name).resolve()
    if not repo.is_relative_to(root.resolve()) or not (repo / ".git").exists():
        return None

    # A same-named checkout may belong to a different organization.
    identity = re.escape(owner + "/" + name)
    origin = re.compile(rf"(?:https://github\.com/|(?:ssh://)?git@github\.com[:/]){identity}(?:\.git)?/?", re.I)
    if not any(origin.fullmatch(line.split()[1]) for line in git(repo, "remote", "-v")):
        return None

    refs = git(repo, "for-each-ref", "--format=%(refname)")
    refnames = {ref.split("/", 2)[2] for ref in refs if ref.startswith(("refs/heads/", "refs/tags/"))}
    refnames.update(ref.split("/", 3)[3] for ref in refs if ref.startswith("refs/remotes/"))
    prefixes = [i for i in range(1, len(tail)) if "/".join(tail[:i]) in refnames] or [1]
    matches = set()
    for i in prefixes:
        candidate = repo.joinpath(*tail[i:]).resolve()
        if not candidate.is_relative_to(repo) or ".git" in candidate.relative_to(repo).parts:
            raise ValueError("Scratchpad resolves outside the working tree")
        if candidate.is_file():
            matches.add(candidate)
    if len(matches) > 1:
        raise ValueError("Ambiguous branch and file path")
    return next(iter(matches), None)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url")
    args = parser.parse_args()
    try:
        path = resolve(args.url, Path.home() / "git")
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    if path is None:
        return 1
    print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
