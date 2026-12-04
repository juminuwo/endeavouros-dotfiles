#!/usr/bin/env python3
"""Render a new Technologies note from JSON on stdin to Markdown on stdout."""

import argparse
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import quote, urlsplit


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} requires nonempty text")
    return value.strip()


def names(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} requires a list of names")
    return [text(name, field) for name in value]


def render(entry, directory, today):
    if not isinstance(entry, dict):
        raise ValueError("expected a JSON object")
    category = text(entry.get("category"), "category")
    status = text(entry.get("status", "watching"), "status")
    projects = names(entry.get("projects", []), "projects")
    fields = {"category": category, "status": status, "updated": today, "projects": projects}
    lines = ["---"]
    for key, value in fields.items():
        scalar = value.isoformat() if isinstance(value, date) else json.dumps(value, ensure_ascii=False)
        lines.append(f"{key}: {scalar}")
    lines.extend(["---", "", "#reference", ""])
    usage = "How We Use It" if status == "using" and projects else "Why It's Interesting"
    for heading, key in (("What It Is", "what"), ("How It Works", "how"), (usage, "relevance")):
        lines.extend([f"## {heading}", "", text(entry.get(key), key), ""])
    links = entry.get("links")
    if not isinstance(links, list) or not 3 <= len(links) <= 6:
        raise ValueError("supply 3–6 research links")
    lines.extend(["## Links", ""])
    for link in links:
        if not isinstance(link, dict):
            raise ValueError("each link requires label and url")
        label = text(link.get("label"), "label")
        label = " ".join(label.splitlines()).replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")
        url = text(link.get("url"), "url")
        parsed = urlsplit(url)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname:
            raise ValueError(f"expected a web URL for {label}")
        destination = quote(url, safe="/:?#[]@!$&'*+,;=%~")
        lines.append(f"- [{label}]({destination})")
    related = names(entry.get("related", []), "related")
    if related:
        if directory is None:
            raise ValueError("supply --technologies-dir to verify related note names")
        existing = {path.stem for path in directory.iterdir() if path.suffix == ".md" and path.is_file()}
        lines.extend(["", "## See Also", ""])
        for name in related:
            if name not in existing:
                raise ValueError(f"missing related note: {name}")
            lines.append(f"- [[{name}]]")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__, epilog=(
        'Fields: category, what, how, relevance, links ([{"label":"…","url":"https://…"}]). '
        'Optional: status (watching), projects (names), related (existing note stems).'
    ))
    parser.add_argument("--technologies-dir", type=Path, help="directory to check for related notes")
    args = parser.parse_args()
    try:
        print(render(json.load(sys.stdin), args.technologies_dir, date.today()), end="")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    main()
