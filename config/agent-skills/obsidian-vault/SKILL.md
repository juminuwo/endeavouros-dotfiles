---
name: obsidian-vault
description: Apply Adrian's local conventions and privacy boundaries when working in ~/Documents/online-personal/, including Imoto Labs notes and Quartz wiki publishing. Use alongside the official Obsidian skills for vault work.
---

# Adrian's vault

Vault root: `~/Documents/online-personal/`. Read its `CLAUDE.md` and any
`AGENTS.md` / `CLAUDE.md` in the target subtree; these live outside the usual
Git workspace and may not auto-load. The root guide has stale `imoto_labs/`
and Career layout references: use `Imoto Labs/` and `Personal/Career/`, and
inspect the target directory before choosing a new location.

Return a link after saving. Only an explicit request for the current note
authorizes opening a new tab in the existing target-vault window. On i3, use
[scripts/vault_window.py](scripts/vault_window.py) from this skill directory:

```sh
scripts/vault_window.py ~/Documents/online-personal 'Personal/My Note.md'
```

Before any desktop `obsidian` command, including `help`, run the helper with
only the vault directory for a read-only window check. If the target window
is missing or ambiguous, use file operations and report any unfulfilled open
request. Launching Obsidian or creating a window requires an explicit request.
For a create-and-open request, save the note first, then use the helper.

This vault uses desktop Sync and the Imoto wiki uses Quartz. A change of
publishing or sync workflow requires an explicit request.

## Locations and local conventions

| Content | Location / canonical guidance |
|---|---|
| Company notes | `Imoto Labs/`; read `Imoto Labs/CLAUDE.md` for naming, frontmatter, meeting/release/project placement and index updates |
| Messaging | `Imoto Labs/Messaging/Messaging.md`, then the relevant product note; current Driver Shield procurement decisions live in `Messaging/Driver Shield.md` |
| Personal notes | `Personal/`; follow the target collection's existing pattern |
| Career | `Personal/Career/AGENTS.md`; use `career-search` or `job-market-tracker` for their respective workflows |
| Personal project ideas | `Projects/` |
| Technology entries | `Resources/Technologies/`; use `tech-wiki` |
| Attachments | `Attachments/` |
| Excalidraw diagrams | `Resources/Diagrams/` |

Use Title Case filenames and folder-named indexes (`<Folder>/<Folder>.md`),
with YAML `type` and `status`; add dates for time-bound notes. Keep the affected
indexes current. Do not create task checkboxes unless explicitly requested
(the vault uses the Tasks plugin). Do not add new material to `Archive/`.

For a personal collection saved from chat, preserve the requested folder/title
spelling. Put each draft in its own note (`type: reference`, `status: draft`,
`date`), create the collection index (`type: index`, `status: active`, `updated`),
and link new collections under `Personal/Personal.md` → `Sections`.

## Privacy and the Imoto wiki

`Personal/` and personal `Projects/` are private. Only `Imoto Labs/` is synced
into the Quartz wiki. Store Imoto credentials in `Imoto Labs/Credentials/`,
which the publish script excludes from the Git copy.

Ordinary Imoto notes, including Messaging and Discovery, are intended for the
org wiki: omit `draft` or use `draft: false`. Use `draft: true` only when a note
should be hidden. A note's `status: draft` is separate from publish visibility.
Quartz draft/ignore filters hide rendered pages; they do not keep source files
out of the wiki Git history. Keep secrets out of synced content.

Publishing details and commands are in [references/publishing.md](references/publishing.md).
Read that reference when publishing, changing visibility, or restructuring
Imoto navigation.
