# endeavouros-dotfiles

Personal EndeavourOS (i3 + Kitty + zsh) configuration. Installed via [dotbot](https://github.com/anishathalye/dotbot) for user-owned symlinked configs, plus a small `host-install` script for configuration that needs to live in fixed system paths.

## Installation by machine

**MAIN** is the original Intel/NVIDIA desktop that owns the external drive mirror and the scheduled services configured for that host. A new EndeavourOS machine starts with the shared i3, Kitty and zsh setup and can enable desktop session recovery with its own user units.

| Command | Scope |
| --- | --- |
| `./install-packages` | Installs the shared pacman and AUR package manifests, including `i3-resurrect`. |
| `./install` | Links user configuration and scripts through Dotbot and bootstraps the shared handbook. |
| `./host-install --user-unit UNIT...` | Copies the named user units and reloads the user systemd manager. Enable the selected units separately. |
| `./host-install` | Applies the full MAIN setup. Installs hardware packages and Brave policy, enables the drive mirror, and provisions the host's user services and timers. |

### New machines and laptops

```bash
git clone --recursive https://github.com/juminuwo/endeavouros-dotfiles ~/git/endeavouros-dotfiles
cd ~/git/endeavouros-dotfiles

./install-packages    # 1. install pacman + AUR packages (uses yay)
gh auth login         # 2. required once for private Imoto Labs repositories
./install             # 3. clone shared handbook and symlink local config
```

Follow the desktop session setup from Kitty in i3 to enable automatic saves and verify the first snapshot. Install other user services individually as needed. On a laptop, install `acpi` and uncomment the battery block in the i3blocks config. [Desktop session setup](#set-up-desktop-session-recovery) · [i3blocks config](config/i3/i3blocks.conf)

### Optional monitor controls

For an external display that supports DDC/CI, enable DDC/CI in its on-screen menu. After the shared install, run these commands from the repository in Kitty.

```bash
./install-monitor
i3-msg restart
```

The shared install skips the monitor packages. The optional installer asks before installing missing packages with yay. Choose the display by number. Setup checks for a serial number and reads both brightness and contrast before enabling the sun button beside volume. If either read fails, check the monitor in `ddcui` and rerun setup.

Left-click or right-click the sun to open the sliders directly beneath the bar. Drag to preview a value and release to apply it. The panel closes after 10 seconds of inactivity. Dragging and save confirmations pause the timer. **Save as default** asks you to confirm both values before replacing the saved pair. **Restore default** reapplies the saved pair. Click outside the panel, click **Close** or press Esc to dismiss it. The initial default is the pair read during setup. Rerunning setup for the same display keeps the saved pair. Selecting a different display replaces it. Settings live in `$XDG_STATE_HOME/monitor-control.json`, normally `~/.local/state/monitor-control.json`.

### MAIN and its replacement

Start with the shared install above. When provisioning MAIN or a machine taking over its role, check that its GPU driver matches the installed kernel and identify the source and backup drives before running `./host-install`. Follow the relevant service setup for local accounts, mounts and credentials. [MAIN hardware manifest](config/host/packages-host-repo.txt) · [MAIN service setup](#main-service-setup)

The Dotbot manifest maps destinations to their repository sources. After changing a link, rerun `./install`. Reload i3 after editing its config, signal a changed i3blocks block with its configured signal, and restart a service after changing the script it runs. [Dotbot manifest](install.conf.yaml)

### Grok Build on Linux

The AUR manifest installs `spacex-grok-build`, which provides `cursor` and conflicts with `cursor-bin`. Start the desktop app with `grok-build`. Choose a local agent and open `~/git` for the shared `AGENTS.md` instructions. For interview practice, type `/career-search` in a new local chat and select the skill before starting voice chat.

Dotbot links the shared [skills](config/agent-skills) into `~/.agents/skills/` for Grok Build and Codex. The desktop app also reads the planner from `~/.claude/agents/kanban-planner.md`. Keep one source per skill and leave the app-managed `~/.cursor/skills-cursor/` directory alone. Local links do not provision cloud agents. [Grok skill discovery](https://docs.grok.com/build/agents-window/skills) · [Subagent locations](https://docs.grok.com/build/agents-window/subagents)

### Obsidian skills

Six official Obsidian skills are vendored unchanged. The [manifest](config/agent-skills/obsidian-vendor.json) records their names, upstream revision and SHA-256 hashes. To refresh, copy those six directories, including references, from `plugins/obsidian/skills/` at a reviewed upstream commit. Copy its `plugins/obsidian/LICENSE` to [OBSIDIAN-LICENSE](config/agent-skills/OBSIDIAN-LICENSE) and update the manifest from that checkout. Keep local behavior in [obsidian-vault](config/agent-skills/obsidian-vault/SKILL.md). Rerun `./install` if skill links change, then reload skills or restart the agent. [Upstream repository](https://github.com/obsidianmd/obsidian-skills)

## Whole-desktop session recovery

Project workspaces autosave every five minutes. The full desktop restores at graphical login. Use the power menu to save before logout, reboot or shutdown. It aborts the power action if saving fails. An external shutdown can close windows before capture finishes. Save unsent input and editor buffers in their applications. Keep Codex history available for conversation recovery.

| Operation | From the desktop | From the terminal |
| --- | --- | --- |
| Save the whole desktop | Alt+Y → **save entire desktop**, or power menu → **Save session now** | `save_i3_session.sh` |
| Check the last complete desktop and latest project save | Alt+Y or power menu → **Session save status** | `desktop-session status` |
| Save project workspaces | Alt+Y → **save all projects** | `project-switch save` |
| Inspect the project snapshot | | `project-switch status` |

A failed capture leaves the previous complete desktop available. Project snapshots can be newer. Saved generations live under `$XDG_STATE_HOME/{desktop-session,project-switch}`, defaulting to `~/.local/state/`.

- **Incomplete desktop restore.** Fix the missing app named in the error and run `desktop-session restore` to resume. Automatic project saves resume once project restore completes. For an interrupted project-only restore use `project-switch restore`.
- **Missing `i3-resurrect`.** Install it with `yay -S --needed i3-resurrect` before saving the whole desktop. It is included in `./install-packages` on new installs.
- **Unused Codex tabs.** Manual saves, autosaves and confirmed restarts close single-pane tabs when the daemon confirms an unused conversation and the prompt is empty. Drafts, split tabs and unverified sessions can still defer capture. Active side threads and ambiguous conversation IDs can block saving. Finish active side work before retrying. Temporary side chats have no recoverable conversation history.
- **Automatic save repair.** A failed manual or scheduled save queues a scoped Codex worker. A desktop notification announces each repair when it starts. It can retry capture or save projects independently during an incomplete desktop restore. It verifies a new snapshot and limits repeated attempts for the same failure to once per 30 minutes. Check `desktop-session status` or `journalctl --user -u desktop-session-repair.service`. New Codex clients display their thread ID in the footer so verified duplicate project tabs can be saved while both stay open.
- **Missed project autosave.** Inspect `systemctl --user status desktop-session-save.timer` and `journalctl --user -u desktop-session-save.service -n 30`.

### Set up desktop session recovery

Run these from the repository in Kitty after `./install-packages` and `./install`. The unit install uses your user systemd manager and needs no sudo. Use the same commands to repair a partial installation.

```sh
./host-install --user-unit desktop-session-save.service desktop-session-save.timer desktop-session-shutdown.service desktop-session-repair.service desktop-session-repair.path
desktop-session restore
systemctl --user enable --now desktop-session-save.timer desktop-session-shutdown.service desktop-session-repair.path
desktop-session save
desktop-session status
```

## Codex server updates and recovery

At login, desktop restore updates an existing offline Codex daemon to match the installed CLI before reopening applications and conversations. A failed update warns and lets restore continue. An active daemon, an i3 reload or a retry of the same restore skips the update.

For a version mismatch during an active session, wait until the next fresh login or use the planned restart below. Compare the CLI and running daemon with `codex app-server daemon version`. Session discovery against a shared daemon requires version 0.160.0 or newer.

1. Save unsent input, then run `codex-session-restart preflight` to check whether the current sessions support restart.
2. When active Codex work can be interrupted, choose **restart Codex server and sessions** in the project switcher and confirm. It saves the desktop and resumes the captured conversations in their Kitty panes.
3. Verify that the clients reconnected. Complete any feature-settings dialog. For a failed restart, inspect `journalctl --user -u 'codex-session-restart-*'` and choose the confirmed action again in the same desktop login. Recovery state is in `$XDG_STATE_HOME/desktop-session/codex-restart.json`. A new login uses normal desktop restore.

For a separately managed daemon upgrade, the command is `codex app-server daemon update --from-cli --yes`. When using a temporary systemd service, set `RemainAfterExit=yes` before starting it and keep the service running while the daemon belongs to its cgroup. Stopping the service can terminate the daemon. After preserving drafts, relaunch clients that failed to reconnect using `codex resume <conversation-id>` with their saved IDs.

## Hermes state and backups

Keep live Hermes sessions, credentials and databases outside Git. Store the restic repository password in a password manager. When moving the backup job to a replacement machine, restore the password to `~/.config/restic/hermes-password` before enabling the backup timer. Initialize the repository only when creating a new backup. [Backup script, paths and retention](config/bin/backup-hermes-restic)

Inspect the scheduled run with `systemctl --user status hermes-restic-backup.timer hermes-restic-backup.service`. For failures, use `journalctl --user -u hermes-restic-backup.service -n 80`. Run `backup-hermes-restic` to take a backup manually.

## User services

Keep personal daemons under `default.target`, project daemons under `work.target`, and scheduled jobs under `timers.target`. Inspect the host with `services-workflow audit` and `services-workflow failed`. Use `services-workflow work status`, `start`, `stop` or `logs` to operate the work group.

## Scheduled dotfiles autoupdate

Hermes sends the daily scan at 19:00 to the configured Discord DM and checks for approval replies every five minutes. Review the current snapshot with `dotfiles-autoupdate show`. When the notification asks to update the repo, reply exactly `approve dotfiles` to authorize a commit and push to `origin/main`. Ignore the message to let the next scan replace it, or clear it with `dotfiles-autoupdate reject`.

The local commands are `dotfiles-autoupdate scan` for a fresh snapshot, `approvals` to process DM replies and `apply` to commit and push the displayed snapshot. If apply reports stale state, scan again and review the replacement. If the commit already exists and the push failed, leave the snapshot in place. The monitor retries that push. A branch, origin or working-tree change during push recovery requires manual review.

Keep packages required by shared scripts in the portable manifests, even if a particular machine does not have them installed. Put intentional host-only native packages that the scanner should ignore in the host baseline. A missing-package notice is informational. [Portable pacman manifest](config/packages-repo.txt) · [Portable AUR manifest](config/packages-aur.txt) · [Host drift baseline](config/host/packages-extra-native-baseline.txt)

## MAIN service setup

- Identify the source and backup drives before enabling their weekly mirror. [Drive sync setup](config/host/DRIVE-SYNC-SETUP.md)
- Provision the credit-claim account and dedicated browser profile privately. [Credit claim setup](config/host/credit-claim/README.md)
- Start Jellyfin with `docker compose up -d` in `config/host/jellyfin`. Check the media and state mounts first. [Jellyfin Compose file](config/host/jellyfin/docker-compose.yml)
- MAIN uses desktop Calibre. Keep the native library separate from the optional [Calibre-Web setup and repair](config/host/calibre-web/README.md).
- Run Home Assistant with Docker Compose for LAN device discovery. [Home Assistant setup and lifecycle](config/host/home-assistant/README.md)
- Restrict inbound services and Docker forwarding on MAIN. [Firewall setup, tests and rollback](config/host/main-firewall/README.md)
