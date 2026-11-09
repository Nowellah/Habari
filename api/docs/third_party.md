# Third-party tools, models, data and services

Declare these in the pitch. **Check each licence and each platform's terms again before submission**; the notes below are our reading, not legal advice.

## Used in the running prototype

| Item | Used for | Licence or terms |
|---|---|---|
| Django | Web app | BSD-3-Clause |
| Django REST framework, django-htmx | Installed; not essential yet | BSD-3-Clause, MIT |
| requests | HTTP calls to Sunbird, SMS and messaging providers | Apache-2.0 |
| PyYAML, python-dotenv | Lexicon file, settings | MIT, BSD-3-Clause |
| pydantic | Rule engine result types | MIT |
| Leaflet | Heat map | BSD-2-Clause |
| OpenStreetMap tiles | Heat map background | Data ODbL; follow the OSM tile usage policy (use another tile server for heavy use) |
| Keyword-weighted retrieval (own code in `ai_service/engine/retrieval.py`) | Answers a child's question from a reviewed knowledge base (`content/knowledge_en.json`, draft text) | Own code |
| Node.js test runner | Extension tests | MIT |
| PostgreSQL, psycopg | Database when DB_NAME is set (SQLite otherwise) | PostgreSQL Licence, LGPL-3.0 |
| React, React DOM, React Router | Web app pages (web/) | MIT |
| Vite, TypeScript, Vitest | Web app build and tests | MIT, Apache-2.0, MIT |
| ngrok | Public URL for SMS/USSD/WhatsApp callbacks during development | ngrok terms of service |

## Ready, used when credentials are set

| Item | Used for | Licence or terms |
|---|---|---|
| Telegram Bot API | Telegram channel | Telegram Bot API terms |
| Africa's Talking (SMS, USSD sandbox) | SMS and USSD | Africa's Talking terms; live shortcodes need operator and UCC approval |
| WhatsApp Cloud API (Meta) | WhatsApp channel | Meta Platform and WhatsApp Business terms |
| Sunbird AI API | Language ID, translation, speech to text | Sunbird API terms (check rate limits and commercial use) |
| Sunbird `asr-whisper-large-v3-salt` | Luganda and Runyankore speech to text | MIT (gated on Hugging Face) |
| faster-whisper / OpenAI Whisper | English and Swahili speech to text | MIT |
| Ollama with an open vision model (set by `HABARI_VISION_MODEL`) | Optional check that an uploaded picture matches what the child described; off unless configured; PDFs are not sent | Ollama MIT; check the chosen model card's licence |
| Hugging Face Transformers + a zero-shot NLI model (mDeBERTa or BART-large-MNLI) | Optional triage classifier | Apache-2.0 library; check each model card's licence |

## Not used (noted from earlier plans)

| Item | Why not |
|---|---|
| NLLB-200 | CC-BY-NC (non-commercial), and no Runyankore |
| fastText lid.176 | No Luganda |
| Keycloak, Celery, Docker | Planned; the prototype uses Django groups and simple loops |

## AI tools used to build the prototype

The guide allows AI-assisted coding and writing tools if they are declared. These were used:

| Tool | Who | What it was used for |
|---|---|---|
| Claude Code (Anthropic, Claude Opus 5.5) | Eleanor Nabaloga | Reviewing teammates' branches; merging them and resolving conflicts; restoring the CI workflow; triage rules v0.3 and v0.4; writing hard_test_v2 and benign_test; officer alert, referral status and sextortion reply fixes; tests for these; submission documents (architecture, evaluation, business case, demo script). Every change was run against the test suite and reviewed before it was committed. |
| Claude Code (Anthropic, Claude Sonnet 5.5) | Ampiire | Unifying the backend into Django; four-choice first menu; proof upload with magic-byte checks and officer view; optional vision pre-check; hack and scam keywords; abuse-disclosure and next-steps replies; case tracking screen; tests for these; progress notes. Every change was run against the test suite. |
| _Team members: add any other AI tools you used (for example ChatGPT, GitHub Copilot, Gemini) and what for, before code freeze._ | | |

AI tools did not supply any data about real children. The test messages they helped write are synthetic.

## Data

All evaluation and demo data was written for this project and is synthetic. No real child data and no images of children are used anywhere. Luganda, Swahili and Runyankore text is draft and awaits native-speaker review.

## Models run on the Testbed workstation

| Model | Used for | Licence or terms |
|---|---|---|
| facebook/bart-large-mnli | Zero-shot triage test, 6 Nov 2026 | MIT (check the model card) |
| MoritzLaurer/mDeBERTa-v3-base-xnli-multilingual-nli-2mil7 | Zero-shot triage test, 6 Nov 2026 | MIT (check the model card) |
