# Career workspace for Pi

Run `career` from any directory. Requires Pi 1.0.4-compatible extension APIs, Python 3, and an existing Pi model login (`pi` then `/login`). Career defaults to OpenAI GPT-6 Luna (`gpt-6-luna`); no credentials are copied.

The launcher opens the private Obsidian Career folder and loads this extension. No model call occurs just to browse. The vault's existing job-market collector supplies vacancies. The extension supplies normal terminal navigation, discussions with the selected role/profile loaded, shortlisting and versioned application drafts.

## Keys

- Arrows / j,k: select; Tab or 1–4: Discover, Shortlist, Applications, Dismissed.
- Enter: action menu; /: text filter; f: role-family filter; v: expanded detail.
- g: agent prompt filter — describe roles, edit the prompt, reapply, search thoroughly or clear it.
- c: tailor CV and discuss in a dedicated Kitty tab; a: discuss; s: shortlist; d: dismiss; u: restore; p: prepare draft.
- o: open listing or draft; m: confirm already applied; r: reload saved data.
- ?: help; Esc/q: chat; Ctrl+Alt+C or `/career`: return to the board.

Newest posted is the default order, with undated roles last. Press **h** to toggle the past 24 hours (source posting date, UTC), or **t** to switch to relevance. Relevance ordering favours Senior DS titles, then other DS, applied science and MLE. Scores within those groups are historical tracker scores, not fresh fit judgments. The agent checks requirements when discussing/preparing; it cannot infer live vacancy status solely from an HTTP 200 response.

Press **s** to save a role, then **2** to find it in Shortlist, including after restarting. Preparing a draft moves it to **3 — Applications**. Filters apply to every destination: clear **g**, **/** and **f** filters if a saved role seems missing.

## Tailor a CV

Press **c** on a vacancy or select **Tailor CV & discuss** from Enter. The first visit to an active role starts a Codex discussion using the career-search tailoring workflow. It checks the listing, loads your master CV and evidence, and saves a complete draft under `Applications/<job-id>/CV-vNNN.md`. The Applications board picks up the saved draft. The reply leads with whether to apply and why, and links the generated PDF in `~/Documents/CVs/temp/`. Discuss revisions in the same tab. Say **I applied** to file the submitted version in `~/Documents/CVs/` and record the submission.

Press **c** again to focus the open tab or resume its conversation after closing it. Each Career root and job has its own Codex working directory under `$XDG_STATE_HOME/career/codex` (default `~/.local/state/career/codex`). Codex manages the conversation history. Kitty remote control must be available through `KITTY_LISTEN_ON`. The original **p** action still prepares a broader application pack.

## Agent prompt filter

Press **g** and describe what you want, e.g. “Look for forecasting roles, including tangential work in demand, capacity and inventory planning.” Quick search uses existing titles, listing summaries, fit notes and location/pay/work-pattern information for all active and saved roles in one selection request, then checks candidates against cached descriptions/excerpts. It generates no extra summaries. Roles missing both a meaningful summary and fit notes always reach description checking, even if the selector omits them. It does not require a literal title match, collect new vacancies or verify live listings. Roles with insufficient evidence may appear as **uncertain** rather than invented matches. Each included role displays a direct/related/tangential/uncertain label and reason. Direct matches sort first in relevance order.

A separate structured request reads count/range, different-company and random-sampling instructions. Final curation applies these after all cached and fresh assessments, including thin-evidence roles. For bounded random requests, quick selection can use a diverse reserve pool capped at three times the requested maximum, plus thin-evidence roles; ordinary searches remain broad. Random sampling draws companies uniformly first when distinct companies are requested, then a role within each company. Company identity uses case/whitespace normalization only; missing/unknown companies cannot establish distinctness. A range returns up to its maximum. If fewer than its minimum are found, the board reports the checked-candidate shortage and suggests thorough search. It never fills the result with nonmatches. Counts apply to the agent result before other board filters. Cached Reapply preserves the same random set; changed evidence/prompt/mode or model can produce a fresh sample.

The filter intersects the current destination, text filter and role family. **g** works even with no visible matches. **Clear** disables the agent filter and retains its prompt; it does not clear the other filters or change shortlist/application decisions. **Edit** prefills the last successful prompt. **Reapply** runs that prompt against a fresh snapshot. New/changed roles are flagged for reapplication; unassessed new roles are not silently treated as nonmatches. A failed/cancelled run keeps the previous result intact. Escape cancels while matching.

**Search thoroughly** skips listing selection and checks every eligible role against the fuller cached evidence. It can find details omitted from summaries; it still does not verify live vacancies. Valid full-description assessments can be reused in either mode, but quick-search exclusions never count as thorough checks. Repeating the same prompt and inventory restores cached results without model calls. Cache keys include model, mode, prompt and actual evidence; a changed or expired description invalidates relevant work.

Filter state is appended to the Pi session and can be restored by `career --continue` once Pi has persisted that session. A brand-new session with no normal assistant message may not flush to disk, so its filter view may be lost on restart. A fresh `career` session starts unfiltered. Shortlist and application decisions are saved independently in the vault and are unaffected by this limitation. Matching uses the selected Career model; ordinary browsing remains local. Results publish only when every batch is complete and validated.

Completed model output is validated before use. Repeated exact candidate IDs are deduplicated; unknown IDs are never guessed or normalized. Invalid JSON, schemas, unknown IDs or malformed full assessments get at most one corrective request per selection/batch, using the same evidence. A second invalid response reports its specific validation failure and keeps the previous filter. Transport errors, cancellation and incomplete model responses do not trigger corrective requests. Quick search never silently falls back to checking the whole inventory.

## Storage and boundaries

Default root: `~/Documents/online-personal/Personal/Career`. Set `CAREER_ROOT` for an isolated fixture or another vault. Inventory is read-only: `Job Market/data/job-listings.json`. Reusable filter artifacts live in `data/agent-filter-cache/`, separate from decisions, with atomic content-addressed writes. Interactive decisions live in `data/career-workspace.json`; the generated `Career Board.md` is a readable projection. Existing tracker user states are inherited until the first explicit interactive decision. TUI choices are not synced back into the old tracker; this avoids racing its whole-file saves. The manual Application Pipeline remains untouched.

Versioned packs live at `Applications/<job-id>/Application-vNNN.md`. Preparing does not mean submitted. A mark-applied action records user confirmation only; no application or message is sent. Profile context is taken from existing CV, references, strategy and search-state notes; practice never blocks search.

The backend serializes writes with a stable sidecar flock and checks observed per-role revisions. A failed board projection leaves the JSON decision intact and can be repaired with r. A failed state commit after a pack write reports its retained path; a later draft never overwrites that orphan. Backend operations have a bounded UI timeout; after a timeout reload before repeating an action.

## Development

- `node --test config/career/test_*.mjs`
- `python -m unittest discover -s config/career -p 'test_*.py'`
- `CAREER_ROOT=/path/to/copied-fixture config/bin/career --offline`

Use fixture vaults for stateful UI tests. Real inventory may be used for read-only smoke checks. Extension modules use packages provided by the installed Pi runtime; no project npm install is necessary. The launcher is linked by dotbot. Pi is a portable AUR dependency in the repository package list.

Extend the role action menu and backend commands together. Keep navigation/status changes deterministic; use the model for interpretation and prose. Read the root DESIGN.md and preserve the stored-state guards when adding actions.
