---
name: dotfiles-autoupdate
description: Handle Discord approval replies for the EndeavourOS dotfiles scheduled host scan. Use when the user says approve, show, or reject dotfiles.
---

Run the installed `dotfiles-autoupdate` command for the current snapshot.

- **Show dotfiles** — run `show` and return the details.
- **Reject dotfiles** — run `reject` and relay its result.
- **Approve dotfiles** — run `show`, match the snapshot to the user's approval, then run `apply`. Approval authorizes committing and pushing those changes to `origin/main`. Report changed paths, commit and push result in the originating conversation.

If the scan is stale, request a fresh scan. Report other blockers as returned. Leave retry of a committed but unpushed snapshot to the approval monitor. Changes outside the approved snapshot and running either installer require separate authorization.
