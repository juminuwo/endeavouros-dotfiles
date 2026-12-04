---
name: job-market-tracker
description: Collect, deduplicate, score, and review Adrian's UK applied-ML job market. Use for daily Hermes vacancy scans, the private Obsidian Job Market dashboard, source health, opportunity prioritisation, calibration, or updating job-review status. Never use it to scrape LinkedIn, submit applications, or contact recruiters.
---

Use `scripts/job_market_tracker.py` for collection, state and dashboard rendering. For API credentials or board configuration, see [source setup](references/setup.md). Keep credentials and raw descriptions outside the private Career vault. Keep the Personal tree unpublished.

## Daily Hermes scan

1. Run `run-status`. For a failed workflow, use `resume-run`. Drain and finalize any scoring or ready-to-finalize workflow before collecting again. Start a fresh `collect` for a new scan or when the workflow just recovered has a `collected_at` date before today in local time.
2. Run `pending --limit 30 --output /home/howis/.cache/job-market-tracker/pending.json`. Apply the [scoring contract](references/scoring-contract.md) to every supplied record, including exclusions. Record missing evidence under `uncertainties`.
3. Use Hermes `read_file` to read all of the existing `/home/howis/.cache/job-market-tracker/scores.json` before each overwrite. Use `write_file` for the batch with its exact `run_id`. Unattended Hermes cannot approve shell heredocs, inline Python or code-execution prompts.
4. Run `apply-scores --file /home/howis/.cache/job-market-tracker/scores.json` and repeat from step 2 until the jobs array is empty and pending count is zero. Then run `finalize-run`, `validate` and `alerts`.
5. Return exactly `[SILENT]` when no roles or source failures warrant delivery. Otherwise report each role, employer, location/work pattern, priority/score, fit, gap and official link, plus any source alerts. Use `mark-alerted JOB_ID ...` only for the roles actually reported.

On collection, scoring, apply, finalize or validation failure, use `fail-run --error "bounded non-secret summary"` if a workflow exists. Report the incomplete run and stop.

## Interactive review

Use career-search for shortlists, drafts, interviews and reviews. The current search prioritizes senior Data Scientist roles; automated scores use the earlier applied-ML rubric. Only a user's decision can change their ratings, notes, application state or priority override. The tracker exposes `set-status --help` for its own review state. Report calibration bands after every 25 user ratings; weight changes require an explicit decision.

Use the configured public ATS endpoints and official APIs. Collection excludes LinkedIn automation, applications and recruiter contact. Preserve stale or closed records; reserve `purge-source` for source-license removal.
