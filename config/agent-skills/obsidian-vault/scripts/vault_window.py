#!/usr/bin/env python3
"""Inspect an i3 Obsidian window or open an existing Markdown note in a new tab."""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path


def run(*args):
    return subprocess.check_output(args, text=True, timeout=10).strip()


def active_note(title, vault_name):
    match = re.fullmatch(
        rf"(.+) - {re.escape(vault_name)} - Obsidian(?: [0-9][^\n]*)?", title
    )
    return match[1] if match else None


def find_window(tree, vault_name):
    candidates = []
    pending = [tree]
    while pending:
        node = pending.pop()
        pending.extend(node.get("nodes", []))
        pending.extend(node.get("floating_nodes", []))
        props = node.get("window_properties", {})
        title = node.get("name") or ""
        if (
            node.get("window")
            and props.get("class", "").lower() in {"obsidian", "md.obsidian.obsidian"}
            and node.get("window_type", "normal") == "normal"
            and not props.get("transient_for")
            and active_note(title, vault_name) not in {None, "Settings"}
        ):
            candidates.append(str(node["window"]))
    if len(candidates) != 1:
        raise ValueError(f"Expected one main window for {vault_name!r}, found {len(candidates)}.")
    return candidates[0]


def note_path(vault, relative):
    if relative.is_absolute():
        raise ValueError("Pass a vault-relative note path.")
    resolved = (vault / relative).resolve(strict=True)
    path = resolved.relative_to(vault)
    if path.suffix != ".md" or not resolved.is_file() or not str(path).isprintable():
        raise ValueError("Expected an existing Markdown note with a printable path.")
    return path


def open_note(window, vault_name, path, command=run, pause=time.sleep):
    def check_vault():
        title = command("xdotool", "getwindowname", window)
        if active_note(title, vault_name) in {None, "Settings"}:
            raise ValueError(f"Window {window} no longer identifies vault {vault_name!r}.")

    check_vault()
    reply = json.loads(command("i3-msg", f"[id={window}] focus"))
    if not reply or not all(result.get("success") for result in reply):
        raise ValueError(f"i3 could not focus window {window}.")

    def check_focus():
        if command("xdotool", "getactivewindow") != window:
            raise ValueError(f"Window {window} lost focus.")

    for delay, args in (
        (0.2, ("key", "--clearmodifiers", "ctrl+o")),
        (0.35, ("type", "--clearmodifiers", "--", str(path.with_suffix("")))),
        (0.45, ("key", "--clearmodifiers", "ctrl+Return")),
    ):
        pause(delay)
        check_vault()
        check_focus()
        command("xdotool", *args)
    pause(0.6)
    check_focus()
    title = command("xdotool", "getwindowname", window)
    if active_note(title, vault_name) != path.stem:
        raise ValueError(f"Could not confirm {path} in {vault_name!r}; observed {title!r}.")
    return title


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("vault", type=Path, help="Path to the target vault directory")
    parser.add_argument("note", type=Path, nargs="?", help="Vault-relative .md path; omit for read-only window lookup")
    args = parser.parse_args()
    try:
        vault = args.vault.expanduser().resolve(strict=True)
        if not vault.is_dir():
            raise ValueError(f"Expected vault directory at {vault}.")
        note = note_path(vault, args.note) if args.note else None
        window = find_window(json.loads(run("i3-msg", "-t", "get_tree")), vault.name)
        print(open_note(window, vault.name, note) if note else window)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
