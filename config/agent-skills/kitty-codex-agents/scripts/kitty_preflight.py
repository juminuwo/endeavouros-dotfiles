#!/usr/bin/env python3
"""Read-only launch preflight and post-launch placement check for Kitty tabs."""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path


GIB = 1024 ** 3


def check_disk(total, free, reserve_gib):
    if total <= 0:
        raise ValueError("No disk capacity information for worktree directory.")
    if free < max(10, reserve_gib) * GIB or free * 10 < total:
        raise ValueError(f"Worktree disk has {free / GIB:.1f} GiB ({100 * free / total:.1f}%) free.")


def locate(inventory, window_id):
    if window_id <= 0:
        raise ValueError("Kitty window IDs must be positive.")
    matches = [
        (os_window["id"], tab["id"])
        for os_window in inventory
        for tab in os_window["tabs"]
        for window in tab["windows"]
        if window["id"] == window_id
    ]
    if len(matches) != 1:
        raise ValueError(f"Expected one Kitty window {window_id}; found {len(matches)}.")
    return matches[0]


def check_caller(inventory, coordinator):
    identified = [window["id"] for item in inventory for tab in item["tabs"]
                  for window in tab["windows"] if window.get("is_self")]
    if identified and identified != [coordinator]:
        raise ValueError("The coordinator ID disagrees with Kitty's calling window.")


def verify(inventory, coordinator, recorded_os, child):
    parent_os, parent_tab = locate(inventory, coordinator)
    child_os, child_tab = locate(inventory, child)
    if parent_os != recorded_os or child_os != recorded_os or parent_tab == child_tab:
        raise ValueError(f"Expected a separate child tab in coordinator OS window {recorded_os}.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--coordinator", type=int, default=os.environ.get("KITTY_WINDOW_ID"))
    parser.add_argument("--to", default=os.environ.get("KITTY_LISTEN_ON"), help="Verified Kitty control address")
    commands = parser.add_subparsers(dest="action", required=True)
    before = commands.add_parser("before", help="Print the coordinator OS window ID")
    before.add_argument("directory", type=Path, help="Existing worktree parent directory")
    before.add_argument("--reserve-gib", type=int, default=10)
    after = commands.add_parser("after", help="Check the window ID returned by launch")
    after.add_argument("os_window", type=int)
    after.add_argument("child", type=int)
    args = parser.parse_args()
    if args.coordinator is None:
        parser.error("resolve the coordinator and supply --coordinator or KITTY_WINDOW_ID")
    try:
        if args.action == "before":
            if not shutil.which("codex"):
                raise ValueError("codex executable missing from PATH")
            if not args.directory.is_dir():
                raise ValueError(f"Expected existing directory: {args.directory}")
            disk = shutil.disk_usage(args.directory)
            check_disk(disk.total, disk.free, args.reserve_gib)
            subprocess.run(["free", "-h"], stdout=sys.stderr, check=True)
        cmd = ["kitty", "@", "ls"]
        if args.to:
            cmd.extend(["--to", args.to])
        inventory = json.loads(subprocess.check_output(cmd, timeout=10))
        check_caller(inventory, args.coordinator)
        if args.action == "before":
            print(locate(inventory, args.coordinator)[0])
        else:
            verify(inventory, args.coordinator, args.os_window, args.child)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
