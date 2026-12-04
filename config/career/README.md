# Career workspace for Pi

Run `career` from any directory after installing the dotfiles and logging into Pi with `/login`. The launcher uses the private Career folder under `~/Documents/online-personal/Personal/`. Set `CAREER_ROOT` to use another folder.

Use **?** for the keyboard guide, **Enter** for role actions and **Ctrl+Alt+C** or `/career` to return to the board from chat.

- **s** saves a role under **2 · Shortlist**. Drafts appear in **3 · Applications**. If a role disappears, check the text, role-family and agent filters.
- **g** searches existing evidence. Quick search checks selected candidates. Choose **Search thoroughly** to check all eligible cached descriptions when summaries omit relevant details. A filter never verifies whether a vacancy is still open.
- **c** starts or resumes the role's CV conversation in Kitty. It requires remote control through `KITTY_LISTEN_ON`. Review the draft PDF under `~/Documents/CVs/temp/`. Say **I applied** after submitting to file the submitted version. **p** prepares a broader application draft.

Decisions live in the vault's `data/career-workspace.json`. If the board projection fails, press **r** to rebuild it. If a save times out, reload before retrying. The tracker inventory and manual Application Pipeline have separate owners.

Use a fixture vault for stateful UI tests. From the repository root:

```sh
node --test config/career/test_*.mjs
python -m unittest discover -s config/career -p 'test_*.py'
CAREER_ROOT=/path/to/fixture config/bin/career --offline
```
