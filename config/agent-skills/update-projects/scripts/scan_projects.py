#!/usr/bin/env python3
"""Report Git evidence for immediate child checkouts. Writes JSON to stdout."""

import argparse
import json
import os
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path


def git(repo, *args):
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", "-C", str(repo), *args],
        capture_output=True,
        env={k: v for k, v in os.environ.items() if k not in {
            "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
        }},
    )
    if result.returncode:
        raise ValueError(os.fsdecode(result.stderr).strip() or "git command failed")
    return os.fsdecode(result.stdout)


def inspect(repo, now, maintenance):
    records = iter(git(repo, "status", "--porcelain=v2", "--branch", "-z",
                       "--untracked-files=all", "--ignore-submodules=none").split("\0"))
    branch = oid = None
    changes = {"staged": [], "unstaged": [], "untracked": [], "conflicted": []}
    for record in records:
        if record.startswith("# branch.head "):
            branch = record.removeprefix("# branch.head ")
        elif record.startswith("# branch.oid "):
            oid = record.removeprefix("# branch.oid ")
        elif record.startswith("? "):
            changes["untracked"].append(record[2:])
        elif record.startswith(("1 ", "2 ", "u ")):
            kind = record[0]
            fields = record.split(" ", {"1": 8, "2": 9, "u": 10}[kind])
            xy, path = fields[1], fields[-1]
            if kind == "2":
                next(records)  # Original name is a separate NUL-delimited field.
            if kind == "u":
                changes["conflicted"].append(path)
            else:
                if xy[0] != ".":
                    changes["staged"].append(path)
                if xy[1] != ".":
                    changes["unstaged"].append(path)

    if oid is None or branch is None:
        raise ValueError("git status omitted branch information")
    commit = None
    activity = "No commits"
    if oid != "(initial)":
        date, subject = git(repo, "show", "-s", "--format=%cI%x00%s", oid).rstrip("\n").split("\0", 1)
        timestamp = datetime.fromisoformat(date)
        activity = "Active" if timestamp >= now - timedelta(weeks=2) else "Paused"
        commit = {"id": oid, "date": date, "subject": subject}
    return {"name": repo.name, "branch": None if branch == "(detached)" else branch,
            "detached": branch == "(detached)", "commit": commit,
            "status": "Maintenance" if repo.name in maintenance else activity,
            "dirty": any(changes.values()), "changes": changes}


def scan(root, expected, maintenance, now):
    projects = []
    errors = {}
    seen = set()
    for path in sorted(root.iterdir()):
        marker = path / ".git"
        if not (marker.exists() or marker.is_symlink()):
            continue
        seen.add(path.name)
        try:
            projects.append(inspect(path, now, maintenance))
        except (OSError, ValueError) as error:
            errors[path.name] = str(error)
    recent = sorted((p for p in projects if p["commit"]),
                    key=lambda p: datetime.fromisoformat(p["commit"]["date"]), reverse=True)
    return {"projects": projects, "scanned": len(projects), "errors": errors,
            "missing": sorted(set(expected) - seen), "recent_first": [p["name"] for p in recent]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", default=Path.home() / "git", type=Path)
    parser.add_argument("--expect", action="append", default=[], metavar="NAME",
                        help="Report a previously listed checkout if it is missing (repeatable).")
    parser.add_argument("--maintenance", action="append", default=[], metavar="NAME",
                        help="Apply the maintenance status to a known config checkout (repeatable).")
    args = parser.parse_args()
    try:
        report = scan(args.root, args.expect, args.maintenance, datetime.now(timezone.utc))
    except OSError as error:
        parser.exit(1, f"{parser.prog}: {error}\n")
    print(json.dumps(report, indent=2))
    return bool(report["errors"])


if __name__ == "__main__":
    raise SystemExit(main())
