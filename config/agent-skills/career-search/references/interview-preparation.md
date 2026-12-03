# Company interview preparation

Start with the recruiter’s invitation, the vacancy, any supplied candidate pack and the existing application folder under `Personal/Career/Applications/<job-id>/`. Use the submitted CV when known, otherwise identify the prepared version. Match the preparation to the interviewer, stage, time available and topics in the invitation.

## Resource pack

Use the application’s existing index as the landing page. Put a compact **Question / Short answer** table immediately under the title, ahead of application history. Use these four rows and keep each answer to one or two sentences.

| Question | What earns the space |
|---|---|
| Who are the customers? | Identify the paying buyer and day-to-day user. Give a named customer and a decision they used the product to make, where documented. |
| How does it make money? | Describe what buyers pay for and how they are charged. Attribute scale figures and give their time period when known. |
| What does it sell? | Name the main products and explain what customers do with them. |
| How mature is its data science? | State the assessment and the evidence behind it, such as a deployed model, its users or an established team. Describe hiring plans as plans. |

Link the sourced research, stage-specific screening brief, cards when prepared, and supplied candidate materials immediately below the table. In the research note, place source links next to claims and label inferences. If public evidence runs out, turn the most consequential unknown into a question for the interviewer. In the brief, connect likely prompts to specific CV examples. If the invitation and vacancy emphasise different priorities, give Adrian a question that clarifies the role.

## Recall cards

For a recruiter screen, default to **at most eight cards**. Choose one realistic interview question per front. Cover background and genuine motivation, the buyer and business model, a product decision, and the project or collaboration questions signalled by the invitation. Adjust the mix for the actual call.

Write **three or four short bullets per answer**. Start each with a **bold recall cue**, then add just enough detail to speak from memory. Use first person for Adrian’s work and plain language for company facts. For example, a product card asking how a recruiter would use a player valuation could have this back:

- **Estimate** — a fee range for a permanent signing.
- **Inputs** — comparable deals, remaining contract length and market interest.
- **Decision** — is an approach realistic within the club’s budget?

Use this format directly unless Adrian requests a preview. Ask for a personal detail only when it materially improves an answer. Preserve attribution for customer-reported results. If Adrian does not recognise a CV anecdote, use an example he can explain. Phrase a proposed approach as “I would” so it is clear what he has actually done.

## Anki delivery

Keep the canonical cards in `Personal/Career/Interview Prep/<Company> <Stage> Cards.md` and link them from the pack. Follow a working collection such as `TransferRoom Screening Cards.md` for frontmatter, numbered question headings, tags, Answer and Sources sections. Use the Career folder’s `scripts/export_anki_cards.py --source <note> --output <tsv>` to validate and export the selected collection to `Interview Prep/exports/`.

If Adrian asks for suggestions or a preview, give him that. When he asks to create the deck in Anki, use local AnkiConnect to confirm the active profile is Adrian’s and inspect the target deck before writing. On revisions or retries, match existing notes by their stored IDs when available or by a unique front in the target deck. Update fields in place to preserve review history. For a renamed question, identify the original note before adding a card. Add only genuinely new notes.

Read the deck back and check its card count, questions and answer fields against the export, including rendered list items and bold cues. Report the verified deck name. If Anki is unavailable, deliver the validated TSV and identify live installation as pending.
