# Habari progress and pre-freeze checklist

Code freeze: Friday 6 November 2026, 14:00. Tick items as they are finished. Last updated 6 Nov, late morning.

## Done

| Area | What exists |
|---|---|
| Backend | One Django app runs the chatbot, rules, speech helpers and officer dashboard (no separate AI server) |
| Web app | Welcome, age, language, chat, report, confirmation, case tracking, help screens |
| First menu | Four choices: report something, ask a question, talk to someone, add proof |
| Chat replies | Plain next steps ("what do I do now"), abuse-disclosure reply, ask if the child is hurt, "anything else to share" on every update |
| Evidence | Voice notes and proof files (JPEG, PNG, WebP, PDF up to 8 MB) added to the tamper-evident evidence chain; officers view proof with safe headers |
| Proof check | Optional local vision check that the picture matches the story; off unless configured; flags unclear or sensitive images for a person |
| Triage | Keyword rules in English, Luganda, Swahili, Runyankore (draft); new account-takeover rule (hacked, scam, phishing) maps to the scam category |
| Tracking | Timeline screen with steps, time taken, goal time, latest messages; secret word check and lockout; "Track your case" button on the welcome screen |
| Knowledge answers | 30 draft entries answered by retrieval; no generation |
| Languages | Child-facing replies, buttons and status words now exist in English, Luganda, Swahili and Runyankore (Swahili and Runyankore are drafts); tests check every text is present and placeholders match |
| Testbed | Two zero-shot models run on the Testbed Mac Studio (M1 Max, GPU via MPS) with the full evaluation; results and raw output saved in `api/eval/results/`; rules stay the default because the models caught no extra serious cases and raised more false alarms |
| Tests | Django 511 pass, engine 118 pass, no pending migrations (as of the last full run) |
| Docs | Architecture, evaluation (10/38 false alarms, 24/26 serious caught on the fairest set), third-party and AI-tool declarations, business case, demo script |

## Still to do before 14:00

| # | Task | Owner | Notes |
|---|---|---|---|
| 0 | Ask the AI mentor if the NVIDIA GPU workstation is expected for the Testbed evidence, and check the trained models found in `hugging/eval` on the Mac | Both | Do not claim them until we know who made them |
| 1 | Commit and push everything, including `web/vite.config.ts` and the re-run `api/eval/results/*` | Ampiire | Use single quotes in commit messages |
| 2 | Run the full Django and engine test suites on the team machine after the final pull | Ampiire | Run `python manage.py makemigrations --check` too |
| 3 | Build the web app (`npm run build` in `web/`) and click the whole flow once | Ampiire | Report, voice note, proof upload, tracking, help |
| 4 | Record the 3-minute demo video from `docs/DEMO_VIDEO_SCRIPT.md` | Both | Update the script for the four-choice menu, proof upload and tracking screen |
| 5 | Add any other AI tools used to `api/docs/third_party.md` | Eleanor | Placeholder row is still there |
| 6 | Confirm the "trained helper" wording and helplines (116, 999, 112) | Eleanor | Child-facing text must be correct |
| 7 | Ask the mentor which Testbed APIs and GPU models are approved | Both | Needed for the Testbed-use score (10 points) |
| 8 | Pitch deck or talking points and live demo rehearsal | Both | Judges also ask about false positives and false negatives |

## Optional if time allows

- Run the zero-shot classifier and the vision model on the Testbed GPU and record the numbers.
- Blur uploaded images for officers until clicked.
- Auto-refresh on the tracking page.
- Native-speaker review of Luganda, Swahili and Runyankore text (Runyankore is the least certain and should be reviewed first).
- Retention rule for voice and proof files; upload rate limit.
- Merge the three separate keyword vocabularies.

## Known limits (say them honestly in the pitch)

- Triage is keyword rules plus an optional classifier; the evaluation sets are small, synthetic and written by the same people who wrote the rules.
- Text the rules cannot read (Luganda, Swahili) is sent to a person at severity 3 by design, so false alarms are high there (8 of 8 in the benign set).
- The vision check has only been tested with mocked answers, not a real model.
- Speech to text depends on the Sunbird service; it was not reachable in the build sandbox.
- Knowledge answers and local-language text are drafts awaiting review.

## Judging criteria map

| Criterion (points) | Where we show it |
|---|---|
| Testbed use (10) | Item 7 above |
| Technical quality (20) | Tests, evidence chain, one Django app |
| Relevance (15) | Track 5 flow: report, triage, referral, tracking |
| Safety, privacy, ethics (15) | No names needed, secret word, proof check flags, human review, honest limits |
| Innovation (10) | Four-door access, voice notes, proof check, anonymous tracking |
| Marketability (20) | `docs/BUSINESS_CASE.md` |
| Pitch (10) | Item 4 and item 8 |
