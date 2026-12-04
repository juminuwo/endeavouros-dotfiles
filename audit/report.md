# Which instructions earned their context?

**Post-audit update.** The six imported Obsidian skills were subsequently restored to their reviewed upstream versions. The guarded desktop helper now lives in `obsidian-vault`, and the local Bases validator was removed. The size totals, inventory and test counts below describe the original audit snapshot. [Current vendor manifest](../config/agent-skills/obsidian-vendor.json)

For adding a scheduled user unit, the minimal root won the registered comparison. All nine artifacts scored 10/10. The full treatment put 20,558 additional characters of repo instructions and skill catalog in the initial prompt. We found no artifact-quality benefit or penalty. A perfect score in every arm limits what this task can distinguish.

| Condition | Replicate totals | Median | Initial instruction + catalog characters¹ | Repo skills advertised |
| --- | --- | ---: | ---: | ---: |
| A · full | 10, 10, 10 | 10 | 20,668 | 17 |
| B · domain only | 10, 10, 10 | 10 | 886 | 1 |
| C · minimal root | 10, 10, 10 | 10 | 110 | 0 |

¹ Recorded prompt sections, including their wrappers. Other platform context and cumulative token billing are outside this measure. The root file itself is 43 bytes. [Per-run scorecard](scorecard.tsv) · [Observed reads](evidence/reads.json)

## What was tested

Each participant implemented a nightly 02:15 local-time run of the existing services-workflow audit, with catch-up after downtime and fresh-install enablement. The eight binary probes checked the installed timer, normalized calendar, persistence, target, installed oneshot service, CLI invocation and both timer and service enablement. The full host installer ran twice per candidate in a disposable home with a mock service manager and sudo. Seven separate mutations to valid artifacts failed their corresponding probes. A separate model judged preservation of installer behavior and focus, one point each. [Probes](grade.py) · [Raw probe outcomes](evidence/probes.json) · [Judge grades](evidence/judge.json)

The comparison used archived baseline 689ddad, before the new enforcement was available to participants. Every checkout had one parentless commit with no remote. Git object comparison confirmed identical trees within each arm and only treatment-text differences across arms. All omitted the Dotbot submodule equally. B and C retained executable skill helpers and application code, including embedded application prompt strings. B retained the dotfiles approval skill. A included the 17 skills the repo installs for Codex. The eighteenth skill is Hermes-only.

The three arms ran in random order with up to three participants concurrently. Each had a new CLI state directory, filesystem namespace and home. The isolated judge received nine randomly named patches and resulting files. Its commands inspected only the artifact directory. Candidate transcripts, repository histories, condition labels, probes and the answer key were outside the judge's mounts. No scored trial needed replacement. Two preliminary connectivity checks failed before a neutral smoke test succeeded. No preliminary run received the task. [Judge inputs](evidence/judge-artifacts.tar.gz) · [Judge commands](evidence/judge-commands.json)

The protocol was recorded before the first scored run. Its SHA-256 was `6976db2572cacdd952cc3a5dfe28fa194adc8fb7498cf1b6c904a51810da2993`. It required a two-point median gain to select a larger bundle. B failed against C and A failed against C. The project root now contains C's sentence. The live installation retains cross-project preferences and skill discovery for other workflows, so its total default context still exceeds the experimental C environment. [Registered protocol](protocol.md)

## What agents actually opened

- All three A transcripts contained the full global and root bodies plus 17 skill descriptions. No A participant issued a command to read a skill body. All three C participants explicitly reread the minimal root. One B participant reread its domain root.
- Across arms, a broad search opened the dotfiles-autoupdate skill. The command transcripts contain no path-prefixed match from its body. Catalog discovery opened installed skill files on behalf of the CLI. Neither event establishes that the agent consulted the procedure. The Hermes-only wiki skill, README, DESIGN and all skill reference Markdown were among the 31 baseline guidance files with no observed open by any process.
- The inventory lists each path's successful openers. The per-run evidence separates initial bodies, catalog entries and file opens attributed by process. Git metadata refreshes and broad searches are counted separately from explicit reads. Kernel traces identify file opens, not comprehension. Shell command/output transcripts are preserved as compressed JSON. [File inventory](inventory.tsv) · [Read evidence](evidence/reads.json) · [Command transcripts](evidence/)
- Several participants tried verifying units with no user runtime directory. The resulting infrastructure errors occurred across conditions. The new offline timer test supplies an isolated runtime directory and system unit search path. [Regression check](../tests/test_dotfiles_contracts.py)

## Inventory and changes

The baseline had 49 tracked Markdown paths including the CLAUDE symlink, three skill interface YAML files, one agent TOML and six additional application files containing prompt text. The inventory also includes non-prose skill assets, scripts, tests and licenses, with baseline Git blob sizes. No repo-owned Cursor rule was found. The third-party Dotbot checkout is outside the baseline. The 1,025 classified claim groups comprise 454 restatements, 305 enforceable claims and 266 judgments. Each row identifies source lines and evidence or a proposed check. The wording column compares the baseline lines with the working tree. Rewriting or deleting a span does not establish that a check implements it. [Claim ledger](claims.tsv)

Markdown and agent/interface configuration fell from 246,174 to 103,555 bytes, including the new offline Markdown example. That is a 57.9% reduction. The count excludes executable code, test fixtures in other formats and this requested audit. Operator documentation shrank as well as auto-loaded context.

| Prose formerly carrying the rule | Executable replacement |
| --- | --- |
| Root installation, skill and desktop conventions | Dotbot target/executable and skill metadata checks, agent alias checks, systemd lifecycle tests, i3 placement checks for reserved workspaces |
| Drive mirror preflight and troubleshooting | Exact mount-point UUID checks, rsync failure propagation and fixture-only tests for incorrect and changed mounts |
| Obsidian desktop, Bases and technology-note procedures | Guarded window helper, offline Bases validator and example, stdout-only technology-note renderer |
| Project dashboard and kanban procedures | Read-only Git worktree scan, scratchpad path resolution and cross-client agent parity test |
| Agent launch and project wiki procedures | Kitty resource and placement checks, ambiguous wiki mapping rejection and a marker-validated stdout-only update |
| PDF production and delivery | Portrait A4 validation and verified per-version page previews, exercised with real PDFs |

The grouped comparison supports one decision about scheduled-unit maintenance. It cannot estimate an individual document's effect or justify globally removing a skill for CV delivery, publishing, project planning or another unexercised workflow. Those skills remain available. Some surviving claims already describe structured metadata. Other enforcement candidates require work in a different application or remain procedural in this checkout. The claim ledger exposes these cases. No surviving skill has individual positive causal evidence from this experiment.

## Verification and replay

Local verification passed 296 Python tests, 124 subtests and 42 JavaScript tests. The new GitHub Actions job covers the converted contracts. Hosted CI has not been run. The participant timer units were experimental artifacts and were never deployed. [CI workflow](../.github/workflows/dotfiles-contracts.yml)

On this Arch host, with Codex authenticated, these commands create a fresh experiment outside the checkout and write its scores to the new run directory. The runner needs Bubblewrap, strace, systemd's resolver socket and the registered models.

```sh
run=$(mktemp -d)
python audit/trials.py "$run/trials"
python audit/grade.py "$run/trials"
python audit/summarize.py "$run/trials"
```
