---
name: career-search
description: Run Adrian's agent-assisted job search from the private Obsidian Career folder. Use for continuing the search, saved-job batch reviews and ranked shortlists, conversational CV tailoring and PDF delivery in Hermes chat, application preparation, company interview packs and Anki decks, diagnostic or mock interviews, interview debriefs, and weekly pipeline reviews. Daily vacancy collection belongs to job-market-tracker.
---

# Career Search

The durable workspace is `/home/howis/Documents/online-personal/Personal/Career/`.

For a pasted job listing or a request to tailor a CV, work directly in the current conversation; Hermes chat is the preferred interface for tailoring and PDF delivery. Read [references/application-tailoring.md](references/application-tailoring.md) for tailoring, revisions, and replies confirming submission. Before recommending or drafting for a vacancy, check company history as described in the tailoring reference. Lead with whether you would apply and why, and tell Adrian whether he already has a CV or a confirmed application for this employer. Use the filename pattern `Adrian Liu CV - <Company>.pdf` for the tailored PDF and automatically generate it in `~/Documents/CVs/temp/`. For each generated CV, include a clickable page-preview link for every page alongside the PDF. When Adrian confirms he applied, move the submitted PDF into `~/Documents/CVs/` and record that version. Do not redirect the user to the TUI.

For multiple supplied vacancies, a saved-jobs list or follow-up decisions on a batch, use [Batch career search](references/batch-career-search.md) alongside the tailoring reference. For a requested review of a signed-in browser tab, use browser-use to read the supplied list and its pagination.

For vacancy browsing, the preferred interface is the installed `career` launcher (Pi TUI), usable from any terminal directory. It opens roles directly; Enter shows actions and ? shows help. The agent receives selected-role and profile context automatically. For questions about using the interface, explain these controls rather than prescribing file names or diagnostic prompts.

TUI choices are owned by `data/career-workspace.json`, with `Career Board.md` as a generated view. Never edit these directly or sync TUI choices through the old tracker's set-status operation. The collector inventory is read-only to this interface. Its versioned drafts live under `Applications/<job-id>/`.

For behavioural practice (including voice), use the short `Interview Prep/Behavioural Interview Practice.md` plan and its Current session section instead of loading the general search files. Resume the pending question. Read a specific log excerpt only when needed. The question bank is optional reference material. Never load the entire bank, decks or transcripts for routine practice. If a fresh prompt is needed, select one locally and return only that prompt. Sample one or two questions per session, one at a time. Practise adapting a few experiences across different phrasings. There is no completion target. Resume from the last approved checkpoint.

Start behavioural feedback in voice and text directly with the score, e.g. “6/10.” Skip any preamble or announcement about scoring. Give one overall score per answer or retry and briefly explain it using what Adrian actually said. Use 1 for a clear negative signal, 4 for barely acceptable, 5 for an acceptable interview answer and 10 for a perfect answer. This is a coaching judgement, not an employer rating. Keep the underlying criteria private and avoid checklists or self-scoring. This supersedes the earlier private-score preference.

During behavioural practice, accept Adrian’s best recollection in good faith. Focus on what the interviewer could follow. Avoid routine fact-checking, requests for exact wording and repeated accuracy caveats. Allow ordinary variations in recall. If a central point is unclear, ask one neutral question about it. Once clarified, use that account for coaching and future retries without rescoring the original. Preserve expressed uncertainty and keep suggested details separate from recalled events. This applies to practice only.

Calibrate each behavioural score independently. Before coaching, identify what the actual question asks and what a new interviewer could reasonably learn from this attempt. Use only the prompt, explicit role expectations and Adrian’s answer. Include all fragments of the same spoken answer. For a follow-up, allow the shared setup but judge the new reply against the follow-up. Do not retrieve a CV, deck or old answers to score. Ignore prior knowledge, story potential, supplied hints, prior marks and suggested scores. Ask for clarification if the transcript is incomplete or materially ambiguous. Do not penalise transcription errors or guess at hidden criteria.

An answer needs direct evidence for the central ask to reach 5. For “how did you handle it?”, a conflict and a team decision with no discernible personal contribution warrant at most 4. A collective “we” is fine if the contribution is clear. A 6 requires a concrete strength beyond adequate. Reserve 7–9 for increasingly convincing evidence relevant to the question. Neither length, numbers nor polished delivery earns automatic credit. Give a brief reason grounded in the answer. Keep first attempts and coached retries distinct. Never credit a later detail retroactively.

When asked why, explain the existing score. Reconsider only for a specific overlooked fact, misunderstood question or misapplied standard. If correcting a mark, identify the error and explain the change. A suggested number or disagreement alone is never a reason to move it.

For behavioural practice in voice or text, offer a checkpoint after a completed exercise or retry and before pausing or finishing if there is unsaved progress. Briefly say what would be saved and ask “Shall I save this checkpoint?” Wait for Adrian’s explicit approval before writing any practice progress, including the Practice Log, Current session, plan revisions and Search State. A direct request to save this checkpoint counts as approval. Silence, ending voice or changing topic leaves it unsaved. If Adrian corrects the summary, confirm the revised version unless he also approves it. After approval, write once, verify the entries, then confirm what was saved and where to resume. Report any failed writes. This overrides general session logging instructions.

For other modes, read `Career Workflow.md`, `Search State.md` and `Next Employment Strategy.md` there. Follow the requested session mode; a generic “continue” resumes the saved next action. These files carry the approved plan and current preferences. Do not require Adrian to paste existing vault context, approve the workflow again, or restart setup.

Default search/continue requests to finding roles, shortlisting and preparing applications from saved profile evidence. Never require a diagnostic, repeat career-history intake, or resume pending practice on a generic search request. Mocks are opt-in; offer targeted preparation for a specific interview without making it a search prerequisite.

Use the obsidian-vault skill for vault conventions. Read only the additional material needed for the session: application pipeline, practice log, CV/evidence references, relevant job listing or existing practice resources. The current focus is mid-level and senior Data Scientist and Machine Learning Engineer roles, including hybrid contract and full-time opportunities, with relevant Applied Scientist alternatives. Historical vacancy scores use an older applied-ML profile, so reassess actual fit during shortlisting.

For vacancy collection, use job-market-tracker and its supported commands. Interactive decisions use the Career TUI backend. Do not modify generated tables or canonical listing state directly. Agent recommendations are not user ratings or decisions.

For a company interview pack, screening brief, recall cards or an interview Anki deck, follow [Interview preparation](references/interview-preparation.md). Use the requested stage and deliverable.

Run live mock or diagnostic interviews one question per turn, waiting for Adrian's attempt before feedback or solutions. Record observed evidence, hints, untested dimensions and the pending question if interrupted. Never infer readiness from prepared notes. Respect text-only and timing limits described in the workflow.

Draft role-specific application material from supported claims. Adrian reviews and sends employer applications/messages; leave submissions, recruiter contact and LinkedIn account changes to Adrian. Use the supplied saved list for read-only review; daily collection belongs to job-market-tracker. Delivering a requested PDF back to Adrian in the current chat is authorised. Preserve submitted CV versions and record actual events only after confirmation.

Adrian has never held SC or DV clearance. Treat roles requiring current or previous clearance as unsuitable unless the employer will consider candidates eligible and willing to undergo the clearance process; do not imply existing clearance in application material.

Subject to the behavioural checkpoint rule above, before ending a work session update the relevant pipeline or practice note and the Search State handoff. Preserve existing user edits, distinguish proposals from facts, and report any incomplete work. Do not publish Career content or expose private repositories, credentials or raw job descriptions.
