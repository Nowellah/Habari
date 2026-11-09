# Technology stack and why we chose it

Habari lets a child report online harm by chat, SMS, USSD, WhatsApp, Telegram or voice, and gets the case to a trained officer fast. Full licence list: `api/docs/third_party.md`. Design detail: `docs/ARCHITECTURE.md`.

## Summary

| Layer | Choice | Why |
|---|---|---|
| Backend | Django 5.2 (Python) | One codebase serves the channel gateway, officer dashboard and APIs. Built-in auth, groups and admin cover officer roles and supervisors without extra services. Mature security defaults (CSRF, password hashing, escaping). |
| API | Django REST framework | Installed for structured endpoints; the small public endpoints are plain Django views. |
| Database | PostgreSQL in deployment, SQLite for local work and tests | Postgres for concurrent officers and reliable records; SQLite so anyone can run the project and the 550+ tests with no setup. Switched by the `DB_NAME` setting. |
| Child web app | React 19, TypeScript, Vite, React Router | Fast, small, installable app that works on a cheap phone. TypeScript catches mistakes in the chat and tracking screens. Vitest covers its logic. |
| Officer dashboard | Django templates | Server-rendered pages: no second front end to secure or deploy. Reuses the same login and roles. |
| Channels | Own gateway state machine; Africa's Talking (SMS, USSD), WhatsApp Cloud API, Telegram Bot API, web | Children use the phone they have. One gateway means every channel gets the same safety rules and the same case record. |
| Triage | Rules and a lexicon first, optional AI classifier second | Rules are transparent and testable, and can be explained to a regulator. The classifier can only raise severity, never lower it, and serious cases always reach a person. |
| Languages | English, Luganda, Swahili, Runyankore as editable JSON message files | Replies are reviewable by native speakers without touching code. Draft text is marked as draft. |
| Speech to text | Sunbird AI (Luganda, Runyankore), Whisper (English, Swahili) | Sunbird is built for Ugandan languages; Whisper covers the rest. The original recording is kept for the officer next to the words the bot understood. |
| Evidence | SHA-256 hash chain, file-signature checks, size limits | Tamper-evident proof; uploads are checked by their first bytes, not the name the sender gives. |
| Testbed | Mac Studio (Apple M1 Max, 64 GB), PyTorch MPS | Ran two zero-shot models on 187 test messages. Results did not catch extra serious cases and added false alarms, so rules stay the default. Recorded in `docs/EVALUATION.md`. |
| Heat map | Leaflet and OpenStreetMap | Free and open. Shows districts only, and withholds small counts. |

## Privacy choices that shaped the stack

- No name, phone number or exact position is needed to report. A case code and an optional secret word are enough to track a case; wrong words lock the lookup for a while.
- Location is a district only, by design. Exact coordinates are never stored.
- Officers see a summary and flags first, not the raw story, and voice notes and proof files are opened only when needed.
- Test and demo data is synthetic. No real child data or images are used.

## Not used, and why

| Item | Reason |
|---|---|
| NLLB-200 | Non-commercial licence, and no Runyankore. |
| fastText language ID | Does not cover Luganda. |
| Keycloak, Celery, Docker | Planned for production. The prototype uses Django groups and simple background loops to stay small and testable. |

## Built with AI assistance

Claude Code (Anthropic) was used for development and tests by both team members. Every change was run against the test suite. Details: `api/docs/third_party.md`.
