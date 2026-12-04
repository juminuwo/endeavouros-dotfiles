---
name: tech-wiki
description: Research a technology from a URL and create or update its Obsidian Technologies entry.
allowed-tools: [Read, Write, Edit, Glob, Grep, Bash, WebFetch, WebSearch, Agent]
---

Start from the supplied URL. Request it if missing. Use the requested name or the project's official spelling. Read the primary source, including the README for a repository or the abstract for a paper. Consult official docs, the open-source repository and useful independent comparisons or announcements. Ground claims about maturity, adoption and trade-offs in the sources.

Read `~/Documents/online-personal/Resources/Technologies/Technologies.md` and look for an existing entry, including alternate spellings. If found, tell the user and edit that entry in place. Preserve its project context and useful existing material.

For a new entry, run [scripts/render_entry.py](scripts/render_entry.py) with the researched content as JSON on stdin. Its `--help` lists the fields. Review stdout and create `<official name>.md` in the Technologies directory. Pass `--technologies-dir` when citing existing related notes. Link the docs, repository when open source, and supporting resources.

Explain what distinguishes the technology, its core mechanism and trade-offs, and why it matters here. Give a specific project connection only when supplied. Honour the user's status. YOLOv8 and COLMAP are examples of depth for tools in use.

Update the appropriate category table in the index with a wikilink, status and one-line relevance. Keep its existing organization and add a category only if needed. Report the changed note, category, status, summary and related entries.
