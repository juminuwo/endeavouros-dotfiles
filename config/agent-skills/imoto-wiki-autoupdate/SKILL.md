---
name: imoto-wiki-autoupdate
description: Weekly Imoto Labs repo-to-Obsidian wiki updater. Use when a cron job or user wants to scan ~/git for GitHub Imoto-Labs repositories and update bounded project-page activity blocks without hallucinating product claims.
allowed-tools: Bash, Read, Write, Edit, Glob, Grep, MCP
---

# Imoto Wiki Autoupdate

Scheduled writes are limited to activity blocks on mapped project pages. Report proposed changes to human-authored status, positioning and strategy separately.

## Run workflow

1. Run the scanner script:
   ```bash
   python3 /home/howis/git/endeavouros-dotfiles/config/agent-skills/imoto-wiki-autoupdate/scripts/imoto_wiki_repo_scan.py
   ```
   Completion criterion: stdout contains JSON with `repos`, `unmapped_repos`, `changed_repos`, and either wakes the agent or ends with `{"wakeAgent": false}`.

2. If the scanner output ends with `{"wakeAgent": false}`, stop unless the current cron job explicitly requires a Linear activity review. For that weekly Linear-enabled job, continue with the read-only Linear review, but do not edit a project page unless a changed repo or a confidently mapped Linear item warrants an auto-block update.

3. For each `changed_repos[]` entry with a `wiki_page` set:
   - Read the target wiki page.
   - Read only source files identified by the scanner as safe and useful: `README.md`, docs indexes, `package.json`, `pyproject.toml`, and commit metadata. Do not read credentials or local sensitive storage.
   - Put the proposed activity Markdown in a temporary file. Run the [bounded renderer](scripts/render_activity.py) as `python3 render_activity.py ORIGINAL REPO_SLUG BODY` from its script directory. It prints the proposed page. Inspect the diff against the current original and apply only the authorized block change. If the page changed meanwhile, regenerate the proposal.
   - Mention the update window, branch, latest commit, notable commits, dirty/uncommitted state, and source files reviewed.
   - Treat uncommitted local changes as local-only and not shipped.

4. When the Linear MCP server is available, review activity from the preceding seven days using read-only Linear queries. Query only issue, project, document, and **project** status-update metadata. Initiative status updates are optional: some workspaces have Roadmaps/initiatives disabled, in which case an initiative-status query returns an expected capability error. Do not treat that capability error as an MCP connection failure; report initiative activity as unavailable and continue with issues, projects, documents, and project status updates. Do not create, update, comment on, or otherwise mutate Linear.
   - Associate a Linear item with a project page only through an exact repo-title alias or an explicit project/repo link already present in the page or allowed repo docs.
   - Add a `### Linear Activity (past 7 days)` subsection inside the existing auto-managed block only when there is a clear association. Include concise, factual issue/project/document titles and their state or update timestamp.
   - If an item cannot be associated confidently, include it in the cron summary as "unmapped Linear activity" rather than guessing or creating a page.
   - Linear is execution tracking, not a source of durable product positioning. Never use Linear activity to alter human-authored Status, positioning, strategy, customer claims, or deployment claims.

5. For `unmapped_repos[]`:
   - Report missing or conflicting page matches for manual resolution.
   - Add them only to the cron summary as "unmapped Imoto-Labs repos" with repo path, remote, latest commit, and suggested title.
   - If the user explicitly approves auto-creation later, create minimal `type: project`, `status: draft` or `needs_rewrite` pages and add them to a "Discovered Repos" section rather than making product claims.

6. Patch `Projects/Projects.md` only when:
   - A new project page is explicitly created, or
   - An existing row has a clearly stale deployment/status value grounded in repo docs.
   Otherwise leave the index untouched.

7. Verify:
   - Every modified page still has frontmatter with `type:` and `status:`.
   - No file under `Credentials/` or `/mnt/Main/Project Storage/` was read or copied.
   - `git status --short` in `/home/howis/git/driver-management-platform` is not used as proof of vault changes; wiki changes live outside that repo.

Start the body with `## Recent Repo Activity`. Include the last-checked timestamp, source and branch. Report no new commits only when another signal triggered the scan and this repository has none.

## Grounding rules

Allowed sources:

- Git metadata: `git log`, `git status --short`, branch, remotes.
- Repo docs: `README.md`, `docs/README.md`, other docs indexes explicitly linked from README/indexes.
- Project manifests: `package.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`.
- Existing wiki project page.
- Read-only Linear MCP activity metadata from the preceding seven days, only when it has an explicit or exact-alias mapping to the project page.

Forbidden claims unless the source explicitly says them:

- Live/production deployment exists.
- Customer/pilot traction exists.
- Compliance, SOC2, HIPAA, DOT/FMCSA readiness.
- Real PII is approved.
- OCR/model accuracy or settlement match rates.
- ROI/time-saved numbers.

Never use commit messages or Linear activity alone to update product positioning. Commit messages can populate `Recent Repo Activity`, and Linear activity can populate the bounded `Linear Activity` subsection, but human-authored status changes require docs or explicit user direction.

## Cron configuration

Recommended Hermes cron job:

- Name: `imoto-wiki-weekly-autoupdate`
- Schedule: `0 23 * * 5` (weekly Friday 23:00 local time)
- Pre-run script: none. Have the agent run the canonical scanner directly from the cron prompt; Hermes rejects the runtime symlink because it resolves outside the permitted scripts directory. This also lets Linear-enabled runs continue their weekly Linear review when the scanner emits `{"wakeAgent": false}`.
- Skills: `obsidian-vault`, `obsidian`, `imoto-wiki-autoupdate`, `native-mcp`
- Toolsets: `terminal`, `file`, `code_execution`
- Delivery: `discord:isitokaymimi` if weekly notifications are desired; otherwise `local` in CLI-only sessions.

Cron prompt must be self-contained. It should state that the agent is allowed to update only auto-managed blocks and summarize unmapped repos rather than creating broad new pages.

## Verification checklist

- [ ] Scanner ran successfully or emitted `wakeAgent: false`.
- [ ] Every edited wiki file is under `/home/howis/Documents/online-personal/Imoto Labs/Projects/` unless the user explicitly approved broader edits.
- [ ] Each edited page has valid frontmatter with `type:` and `status:`.
- [ ] Summary lists changed repos, skipped repos, and unmapped repos.
- [ ] Linear queries were read-only; mapped and unmapped Linear activity are both included in the summary when Linear was available.
- [ ] No production credentials, secrets, or real driver PII were read into or written into the wiki.
