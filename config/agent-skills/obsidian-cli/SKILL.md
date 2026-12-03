---
name: obsidian-cli
description: Interact with Obsidian vaults using the Obsidian CLI to read, create, search, and manage notes, tasks, properties, and more. Also supports plugin and theme development with commands to reload plugins, run JavaScript, capture errors, take screenshots, and inspect the DOM. Use when the user asks to interact with their Obsidian vault, manage notes, search vault content, perform vault operations from the command line, or develop and debug Obsidian plugins and themes.
---

# Obsidian CLI

Use the `obsidian` CLI to interact with a running Obsidian instance. Requires Obsidian to be open.

## Before using the CLI

**Local workflow policy:** do not open or focus a note unless explicitly asked.
Creating or editing a note is not an open request, and a previous open request
does not authorise opening later work. A request to “open in Obsidian” permits
only a new tab in an existing window for the target vault. Launching the app or
creating a window requires an explicit request for that action.

Before **any** `obsidian` command (even `help`), inspect desktop state without
invoking Obsidian. On this i3 host, use `i3-msg -t get_tree` and inspect window
class/title for an existing Obsidian window and the intended vault. A process
check alone is insufficient: the app may run without the target vault window.
If the matching window is absent or uncertain, do not invoke the CLI; use direct
file reads/writes for note work and report that a requested open was not done.
Do not use `xdg-open`, Obsidian URIs, desktop launchers or browser fallbacks.

## Open a note on i3

For an explicit open request, use the existing vault window's Quick Switcher.
The local `obsidian` launcher can start a second instance even with the vault
already open. Use this desktop workflow for note opens independently of CLI registration.

List candidates across all workspaces, including class `md.obsidian.Obsidian`:

```bash
i3-msg -t get_tree | jq -r '.. | objects | select(.window? and (.window_properties.class // "" | test("obsidian"; "i"))) | [.window, .name] | @tsv'
```

Select the main note window whose title names the exact vault. Exclude Settings
and dialogs. Resolve the requested note to an existing vault-relative path.
Use its path without the final `.md` as the Quick Switcher query. Set
`note_window` to the numeric ID just discovered and `note_query` to that path.
Run the following as one guarded sequence:

```bash
i3-msg "[id=$note_window] focus" >/dev/null
sleep 0.2
[ "$(xdotool getactivewindow)" = "$note_window" ] || exit 1
xdotool key --clearmodifiers ctrl+o
sleep 0.35
[ "$(xdotool getactivewindow)" = "$note_window" ] || exit 1
xdotool type --clearmodifiers -- "$note_query"
sleep 0.45
[ "$(xdotool getactivewindow)" = "$note_window" ] || exit 1
xdotool key --clearmodifiers ctrl+Return
sleep 0.6
xdotool getwindowname "$note_window"
```

Check that the returned title names the requested note and vault before reporting
success. If the target window is ambiguous, focus fails or the title does not
confirm the open, stop and report what you observed.

## Other CLI operations

If the CLI executable is missing, explain how to enable the CLI using
https://help.obsidian.md/cli. It ships with the Obsidian installer; do not install
the unrelated npm package `obsidian-cli`. A CLI connection error may indicate
an unavailable app or a sandbox-blocked local socket; it is not permission to
launch another instance.

The CLI exits with status 0 even when a command fails, so read its output before reporting that a command succeeded.

Quote parameters for the current shell, and pass note text as literal argument data, never as executable shell syntax.

## Command reference

After the existing-window preflight, run `obsidian help` to see all available commands. This is always up to date. Full docs: https://help.obsidian.md/cli

## Syntax

**Parameters** take a value with `=`. Quote values with spaces:

```bash
obsidian create name="My Note" content="Hello world"
```

**Flags** are boolean switches with no value:

```bash
obsidian create name="My Note"
```

Use `overwrite` only when replacing an existing file is intended.

For a create-and-open request on i3, create the file first, then follow “Open a note on i3”.

In `content=`, `\n` becomes a newline and `\t` a tab. Every `\n` and `\t` is converted and there's no escape, so text such as the LaTeX `\theta` or the path `C:\notes` is corrupted. Write content that contains backslashes, or is longer than about 4 KB, directly to the note's file instead.

A dot in a file name is read as the start of an extension. When a name contains a dot, include the extension: `create name="Meeting 2026.11.06.md"`, `rename name="v1.2 notes.md"`, `move to="Archive 2026.10/Note.md"`.

## File targeting

Many commands accept `file` or `path` to target a file. Without either, the active file is used.

- `file=<name>` — resolves like a wikilink (name only, no path needed). `.md` is optional; other file types need their extension, e.g. `file="Projects.base"`. Aliases don't resolve.
- `path=<path>` — exact path from vault root, e.g. `folder/note.md`

## Vault targeting

Without `vault=`, commands target the vault that contains the current directory, then the most recently focused vault. `vault=<name>` only works as the first parameter; anywhere else it's ignored:

```bash
obsidian vault="My Vault" search query="test"
```

Use `vault=` when the user has selected a vault. If the target is unclear and the user has several vaults, ask which one before changing files.

## Common patterns

```bash
obsidian read file="My Note"
obsidian create name="New Note" template="Template"   # a template replaces content=
obsidian create name="New Note" content="# Hello" open
obsidian append file="My Note" content="New line"
obsidian rename path="folder/note.md" name="New name"
obsidian move path="folder/note.md" to="archive/"
obsidian delete path="folder/note.md"
obsidian search query="search term" limit=10
obsidian daily:read
obsidian daily:append content="- [ ] New task"
obsidian property:set name="status" value="done" file="My Note"
obsidian tasks daily todo
obsidian tags sort=count counts
obsidian backlinks file="My Note"
```

Use `rename` and `move`, not filesystem `mv` or `obsidian eval`, so Obsidian can update links to the file. If other notes link to it and Settings → Files and links → Automatically update internal links is off, Obsidian asks in a dialog and the command waits until someone answers. `delete` moves the file to the trash; don't pass `permanent` unless the user asks for it. Prefer `create` and `append` over `eval` for writing note bodies.

Use `total` on list commands to get a count.

**Output options placement:** `--copy`, `--json`, `--md`, `--tsv`, and `--csv` only work **after** the command name. Putting them before the command (or before `vault=`) fails — often as `Command "--copy" not found` — because the first token is treated as the command. Prefer `vault=` first when used; put double-dash options last:

```bash
obsidian tasks todo total --copy
obsidian vault="My Vault" search query="TODO" --copy
obsidian tasks todo format=json   # many list commands also accept format=
# Wrong: obsidian --copy vault="My Vault" tasks todo
```

## Plugin development

### Develop/test cycle

Turn on console capture once with `obsidian dev:debug on`, so messages from the reload are kept. After making code changes to a plugin or theme, follow this workflow:

1. **Reload** the plugin to pick up changes:
   ```bash
   obsidian plugin:reload id=my-plugin
   ```
2. **Check for errors** — if errors appear, fix and repeat from step 1:
   ```bash
   obsidian dev:errors
   ```
3. **Verify visually** with a screenshot or DOM inspection:
   ```bash
   obsidian dev:screenshot
   obsidian dev:dom selector=".workspace-leaf" text
   ```
4. **Check console output** for warnings or unexpected logs:
   ```bash
   obsidian dev:console level=error
   ```

`dev:screenshot` saves to a temporary file and prints its path. A relative `path=` saves inside the vault.

### Additional developer commands

Run JavaScript in the app context (prefer dedicated commands like `rename`, `move`, `create`, and `append` for vault mutations):

```bash
obsidian eval code="app.vault.getFiles().length"
```

Inspect CSS values:

```bash
obsidian dev:css selector=".workspace-leaf" prop=background-color
```

Toggle mobile emulation:

```bash
obsidian dev:mobile on
```

Run `obsidian help` to see additional developer commands including CDP and debugger controls.
