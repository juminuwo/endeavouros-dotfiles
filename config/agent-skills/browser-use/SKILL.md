---
name: browser-use
description: Operate a browser on the user's behalf to navigate tabs and pages, inspect rendered content, interact with site controls, fill forms, and verify results. Use when the user asks to work in their browser or an existing signed-in tab, including a browser on a named i3 workspace. For ordinary web research use search or fetch tools.
---

# Browser use

Identify the requested site, page and action from the conversation. When the user specifies an existing browser, tab, profile or workspace, retain that session. A connector for the site can handle a service-level request; an explicit request to interact with a visible tab calls for that tab.

## Locate and inspect

If browser tooling is available, list its connected pages. Match the actual URL and page content before selecting a target. An isolated automation browser may have a different profile even if it shows the same domain. Use a page snapshot to locate links, fields and controls by their accessible names. Reinspect after navigation, dialogs or rerenders invalidate earlier references.

On an i3 desktop, locate the requested workspace and its windows with a read-only tree query. This example prints X11 window IDs, classes and titles for workspace 1; substitute the requested number.

```bash
i3-msg -t get_tree | jq -r --argjson ws 1 '
  .. | objects | select(.type? == "workspace" and .num == $ws)
  | .. | objects | select(.window?)
  | [.window, .window_properties.class, .name] | @tsv'
```

If connected browser tools cannot reach the intended tab, use the existing desktop window. Set `browser_window` to its discovered numeric ID, focus it, and check the active window. Inspect a window screenshot for the address, page content and controls. Keep screenshots containing private content temporary. Use window-relative coordinates measured from the current capture, accounting for any preview resizing.

```bash
i3-msg "[id=$browser_window] focus"
xdotool getactivewindow getwindowname
```

## Interact and verify

- For navigation and inspection, read the rendered result. Follow relevant links, expand controls or scroll as needed. Opening a tab, clicking a link or requesting a download is only an intermediate step; verify the requested destination, content or downloaded file.
- Prefer targeting a specific DOM element for text entry. With desktop input, verify the active window ID and intended tab, click the intended field, and confirm its focus visually or through accessibility tooling. Before entering sensitive or multiline text, verify the focused field by name or its visible caret. If focus is uncertain, stop typing.
- Enter one field at a time. Pass user text as literal data, such as via stdin to `xdotool type --clearmodifiers --file -`. Inspect the result before moving on. Avoid long Tab sequences across controls. A failed focus change can send text to the address bar, where Enter may issue a search.
- After navigation, saving or adding another item, wait for an observable page change and inspect the new state before continuing. If input lands elsewhere, stop, identify any unintended effect, and disclose it. Check existing entries before retrying an action that might already have succeeded.
- Honor the requested scope. Filling a draft, saving a profile and submitting an application are separate actions. When saving or submitting is authorized, perform it and verify the resulting entry or confirmation. Report what the page actually shows and any outstanding uncertainty.
