---
name: update-projects
description: Check local Git projects for changes or refresh the Obsidian Git Projects dashboard.
allowed-tools: Bash,Read,Write,Edit
---

Run [scripts/scan_projects.py](scripts/scan_projects.py) for current status. For a dashboard refresh, read `~/Documents/online-personal/Projects/Git Projects.md` and pass previously listed names with `--expect` and known config/dotfile repos with `--maintenance`. Preserve entries with inspection errors. Remove missing entries only from a dashboard tracking current local checkouts.

Keep existing categories unless a project's purpose changed. Classify new repositories from their remote and README or manifest. Use **Forks / Checkouts** for upstream copies, the most specific existing category for owned projects, and **Uncategorised** when ownership or purpose is unclear.

On a refresh, update the existing project tables and Project Notes with concise, linked entries. Preserve pending tasks. The Quick Status **Uncommitted Work** warning lists owned projects only. Report the count scanned, dirty projects, recent activity, new entries and unresolved classifications. Answer status-only requests directly.
