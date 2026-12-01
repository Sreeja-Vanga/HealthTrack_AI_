HealthTrack AI

A patient-facing symptom exploration web app. Users describe symptoms in plain language (or tick them from a list). The app understands what they wrote, asks them to confirm anything ambiguous, and then:

ranks possible condition labels with an XGBoost model for the symptoms it was trained on, and
fetches cited information from medical sources (retrieval, "RAG") for symptoms the model does not cover,
while a separate emergency screen warns about red-flag symptoms.

Signed-in users can save assessments, browse history and download a PDF report.

Medical disclaimer. HealthTrack AI is an educational project. It is not a medical device and does not diagnose. The model is trained on a synthetic (mock) dataset; its scores are model scores, not clinically validated probabilities. The emergency rules are conservative heuristics that require clinical review before any real-world use. For severe, sudden or emergency symptoms, contact local emergency services.

1. Requirements checklist (where each is implemented)
Requirement	Where it lives	How to see it in the demo
Free-text symptom input, several symptoms per sentence	frontend/src/pages/SymptomChecker.jsx, backend/nlp/extractor.py	Type: fever and cough for 3 days, my back hurts
Synonyms, typos, semantic matching	backend/nlp/lexicon.py, extractor.py (exact → synonym → body-part rule → typo match → TF-IDF similarity)	feeling queasy, diarrea, my belly really hurts
Negation	extractor._negated	cough but no fever or chills (fever/chills shown as "absent")
Uncertainty	extractor._uncertain	maybe a fever → asks to confirm
Severity and duration	extractor._severity, _duration	severe headache for two weeks → badges on the chips
Duplicate detection	extract() merges repeats; conflicts ("fever" and "no fever") are asked about	fever, high temperature, fever again
Confirm ambiguous matches	pending items in the /api/analyze response, confirmation card in the UI	I just have pain → choose which pain
XGBoost for supported symptoms (existing model, 20 features, same order)	backend/model/ (unchanged), routing in backend/services/analysis.py	fever and cough
Unsupported symptoms → RAG only, never forced into XGBoost	services/analysis.py (route = rag_only)	back pain and sore knees → no scores shown
Mixed → both systems with explicit limitations	route = hybrid plus limitations list	fever, cough, back pain
Real sources with title, publisher, URL; never invented	backend/rag/ (sources.py, store.py, retriever.py)	Source cards under "Information from medical sources"
Exact "couldn't find reliable information" message	rag/store.py (NOT_FOUND)	Any symptom with no matching source
No mandatory API keys; optional local LLM	rag/llm.py (Ollama only, optional)	App works with an empty .env apart from SECRET_KEY and DB settings
Separate conservative emergency module	backend/safety/emergency.py	severe chest pain and I can't breathe
/api/predict preserved, new /api/analyze, server-side validation, secure save	routes/prediction_routes.py, services/analysis.py	Save a result, then check History
Existing records preserved; MySQL + SQLite schema/migrations	database/schema.sql, database/db.py, database/migrate.py, database/migrations/001_hybrid_analysis.sql	DESCRIBE predictions;
Dashboard, history, reports, PDF; RAG-only results don't crash	frontend/src/pages/*, components/AnalysisView.jsx, backend/services/report.py	Save a back-pain-only assessment, open History, Reports, download PDF
Tests (NLP, routing, XGBoost, RAG, DB, API failures, missing keys)	tests/	pytest
2. Architecture
React (Vite)  --JSON/REST-->  Flask API  -->  MySQL (or SQLite)
                                 |
                                 +-- nlp/        free text -> structured symptoms (local, no downloads)
                                 +-- services/analysis.py   routing / orchestration
                                 |        +-- model/    XGBoost (unchanged; 20 fixed features)
                                 |        +-- rag/      cited passages (MedlinePlus / NHS / WHO) in a local JSONL store
                                 |        +-- safety/   independent emergency screen
                                 +-- services/report.py     PDF (ReportLab)

Request flow for POST /api/analyze

Validate the body (types, length ≤ 2000, known checklist names).
nlp.extract turns the text into symptoms, negations, severity, duration and a list of items needing confirmation.
The emergency screen runs immediately on the raw text, even if confirmations are pending.
If anything needs confirmation, the API returns status: "needs_confirmation" and the UI asks; the user answers and the request is re-sent.
Confirmed symptoms are split: supported (one of the model's 20 features) vs unsupported.
Supported → XGBoost. Unsupported → retrieval. Both → both, with limitations stated. None are ever forced into XGBoost.
With save: true (login required), the server recomputes everything and stores it. The client cannot supply results.
Folder structure
HealthTrack-AI/
  backend/
    app.py                  Flask app factory
    nlp/                    lexicon.py, extractor.py
    rag/                    sources.py, store.py, retriever.py, llm.py, ingest.py, corpus/
    safety/emergency.py     rule-based emergency screen
    services/               analysis.py (hybrid), report.py (PDF), auth.py
    routes/                 auth_routes.py, prediction_routes.py, profile_routes.py
    model/                  schema.py (feature order), train_model.py, predict.py, artifacts/
    database/               schema.sql, db.py, migrate.py, migrations/
    data/                   synthetic dataset + generator
  frontend/src/             pages/, components/ (AnalysisView.jsx), services/api.js
  tests/                    test_api.py, test_model.py, test_nlp.py, test_hybrid.py, conftest.py
3. Setup and run (VS Code, Windows PowerShell)

Prerequisites: Python 3.10+, Node.js 18+, and either MySQL 8 or nothing (SQLite works for a quick start). On Mac/Linux use source venv/bin/activate and cp instead of copy.

3.1 Backend
powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env

Edit backend/.env: set a long random SECRET_KEY. No API keys are needed.

3.2 Model

A trained model is included, but a joblib/XGBoost file can fail to load on a different XGBoost version (XGBoostError: input stream corrupted). If you see that, retrain; it takes seconds and keeps the feature order:

powershell
python model/train_model.py
3.3 Database (choose one)

SQLite (quickest). In .env: DB_BACKEND=sqlite and SQLITE_PATH=healthtrack.db, then:

powershell
python database/migrate.py

MySQL. In a MySQL shell in SQL mode (\sql):

sql
CREATE USER 'healthtrack'@'localhost' IDENTIFIED BY 'your-password';
CREATE DATABASE IF NOT EXISTS healthtrack CHARACTER SET utf8mb4;
GRANT ALL ON healthtrack.* TO 'healthtrack'@'localhost';
FLUSH PRIVILEGES;

Then create tables: mysql -u root -p < backend/database/schema.sql (or \source <full path>/backend/database/schema.sql in MySQL Shell). In .env: DB_BACKEND=mysql, DB_HOST, DB_PORT=3306, DB_USER=healthtrack, DB_PASSWORD, DB_NAME=healthtrack.

Upgrading an existing database (keeps all records): python database/migrate.py. This adds four columns to predictions (input_text, route, emergency_level, analysis_json); old rows default to route = 'xgboost_only'. It is idempotent. database/migrations/001_hybrid_analysis.sql has the same change as manual SQL.

3.4 Medical sources (optional pre-load, needs internet)
powershell
python -m rag.ingest --term "back pain"      # one MedlinePlus lookup
python -m rag.ingest --topics                # every unsupported symptom
python -m rag.ingest --url https://www.nhs.uk/conditions/back-pain/ --topic "Back pain"

Without this step, the app fetches from the free MedlinePlus web service the first time a symptom needs it (RAG_LIVE_FETCH=1) and caches the passages locally. Only the symptom name (e.g. "back pain") is sent to MedlinePlus, never the user's full text.

3.5 Run
powershell
python app.py                                  # backend: http://127.0.0.1:5000  (health check: /api/health)

New terminal:

powershell
cd frontend
npm install
npm run dev                                    # frontend: http://localhost:5173
3.6 Tests

From the project root with the venv active:

powershell
pytest
3.7 Optional extras (not required)
Local LLM summaries: install Ollama, pull a model, set OLLAMA_MODEL in .env. The summary is prompted to use only the retrieved passages and is labelled as AI-generated. If Ollama is missing, only passages and links are shown.
ChromaDB retrieval: pip install chromadb, set RAG_BACKEND=chroma (downloads an embedding model on first use; falls back to TF-IDF on any failure).
3.8 Troubleshooting
Symptom	Fix
XGBoostError: input stream corrupted	Retrain: python model/train_model.py
MySQL shell: "Expected ; but found USER"	You are in JS mode. Type \sql
MySQL error 1396 on CREATE USER	User already exists. Use ALTER USER ... IDENTIFIED BY '...'
UI says "Cannot reach the server"	Backend not running, or wrong FRONTEND_ORIGIN
503 "temporarily unavailable"	Wrong DB settings in .env, or MySQL not running
Sources section says "couldn't find reliable information"	No internet to MedlinePlus, or no matching topic. Try python -m rag.ingest --term "back pain"
Odd file errors	Project inside OneDrive: move it to a plain folder such as C:\dev
4. API summary
Method	Endpoint	Auth	Purpose
POST	/api/auth/register, /api/auth/login	–	Account creation, JWT login
GET	/api/symptoms	–	The 20 model-supported symptoms
POST	/api/predict	–	Original endpoint: structured symptoms → ranked scores (unchanged)
POST	/api/analyze	optional	Hybrid free-text workflow (below)
POST	/api/predictions/save	yes	Original save for structured symptoms (unchanged)
GET	/api/predictions/history, /api/predictions/<id>	yes	Own assessments
DELETE	/api/predictions/<id>	yes	Delete own assessment
GET	/api/predictions/<id>/report	yes	PDF report
GET / PUT	/api/profile	yes	View / update profile and password

POST /api/analyze body:

json
{ "text": "maybe a fever and I have pain", "symptoms": ["Cough"],
  "confirmations": {"uncertain:Fever": "yes", "ambiguous:pain": "Headache"}, "save": false }

Response status is one of needs_confirmation (answer the pending list and resend), no_symptoms, or ok. An ok response contains route (xgboost_only | rag_only | hybrid), symptoms (with severity, duration, whether the model supports them), negated, results (model scores, possibly empty), knowledge (source passages per unsupported symptom), emergency, and limitations. save: true requires login (401 otherwise), is refused with 409 while confirmations are pending, and recomputes server-side before storing.

5. Key decisions and why
Extend, don't replace. The trained model, model/schema.py feature order, /api/predict and all old endpoints are unchanged. The new work sits beside them (nlp/, rag/, safety/, services/analysis.py), so old behaviour and old tests keep working.
Local, lexicon-based NLP instead of an LLM. The requirement was no mandatory API keys and no large downloads. A lexicon plus difflib typo matching plus TF-IDF character n-grams (scikit-learn, already a dependency) is fast, deterministic and testable. The cost: English only, and unusual phrasing needs confirmation.
Ask when unsure. Fuzzy matches, hedged mentions ("maybe"), vague words ("pain") and contradictions become confirmation questions instead of silent guesses. This is safer for a health tool.
Hard routing rule. Only symptoms in the model's 20-feature vocabulary reach XGBoost. An unsupported symptom is never mapped to a "nearest" feature, which would produce misleading scores. Tests assert this by making XGBoost raise if it is called for unsupported input.
No bundled medical text. The repo ships no medical passages, so it cannot contain invented content or citations. Passages come from real pages (MedlinePlus web service; NHS/WHO pages via an allow-listed ingest) and keep their title, publisher, URL, licence note and retrieval date. A relevance gate rejects unrelated topics. If nothing passes, the user sees the fixed "couldn't find reliable information" message.
TF-IDF retrieval by default, Chroma optional. No model downloads by default; ChromaDB is an opt-in upgrade.
Safety is a separate module. safety/emergency.py has no dependency on the model or the retrieval code, runs on raw text first, and deliberately over-warns. Its output always says it is not a diagnosis and needs clinical review.
Server recomputes on save. The client sends only the text, checklist and confirmations, never results, so stored data cannot be tampered with.
Additive, idempotent migration. Four nullable/defaulted columns on predictions, plus the full analysis as JSON. Old rows still load (they get route = xgboost_only). One Python migrator handles MySQL and SQLite.
Scores called "model scores". They are not calibrated probabilities, and the UI and PDF say so.
6. Testing: what was actually run

Run in the build sandbox (Python, SQLite): 75 tests passed (the original 18 plus 57 new), and vite build succeeded. The new tests cover: NLP (synonyms, negation scope, uncertainty, ambiguity, typos, duplicates, conflicts, severity, duration, garbage input), routing (supported-only, unsupported-only, mixed, XGBoost never called for unsupported symptoms, feature order), RAG (parsing, domain allow-list, relevance gate, live-fetch failure, caching, no-LLM and unreachable-LLM behaviour, Chroma fallback), safety levels (including negation like "no chest pain"), API validation and failures (bad input, model failure, missing model, missing API keys), login/ownership checks, saving a RAG-only and a hybrid assessment, PDF generation, SQL-injection-style text, and migrating a legacy database without losing records.

Verified by the developer on a real machine: the MySQL migration (DESCRIBE predictions shows the four new columns on an existing database) and starting the application. (See section 8 and add anything else you personally checked.)

Not tested by the AI, so check these yourself:

Against a real MySQL server (the AI only ran SQLite; the MySQL migration path was confirmed by the developer).
Live downloads from MedlinePlus, NHS and WHO. The parsers were tested on fixture data only, and test fixtures are clearly marked and never shipped.
The ChromaDB backend and a real Ollama model.
The UI in a browser (components were only compiled by vite build), including mobile layout and accessibility.
7. Known limitations
Synthetic training data. The model's scores say nothing about real-world accuracy. Ten condition labels and 20 symptoms is very small.
English-only, rule-based NLP. It can miss unusual phrasing or misread sarcasm; it has not been evaluated on a labelled real-world set.
Emergency rules are heuristics. They are not clinically validated and may both over- and under-warn.
Retrieved text is general information. It does not say what is causing the user's symptoms.
JWT is stored in localStorage (simple, but XSS-exposed); no password reset or email verification; no rate limiting.
The free text a user types is stored in the database (input_text) in plain text.
The model file is tied to an XGBoost version (see troubleshooting).
8. AI usage

Tool used: Claude (Anthropic), via the Claude chat interface with its code-execution sandbox. No AI service is called at runtime, and the app needs no AI API key. The optional Ollama integration is local and off by default.

What the AI did

Original project (v1): per the earlier README, the first version of the React frontend, Flask backend, ML training, SQL schema, tests and documentation were generated by Claude from a project blueprint.
v2 upgrade (this submission): Claude inspected the uploaded ZIP and wrote or changed the following:
New: backend/nlp/, backend/rag/, backend/safety/, backend/services/analysis.py, backend/database/migrate.py, database/migrations/001_hybrid_analysis.sql, frontend/src/components/AnalysisView.jsx, tests/test_nlp.py, tests/test_hybrid.py.
Modified: routes/prediction_routes.py (/api/analyze, extended history loading), services/auth.py (optional-login helper), services/report.py (PDF), database/db.py and schema.sql, requirements.txt, .env.example, frontend SymptomChecker, Results, Dashboard, History, Reports, Common.jsx, api.js, App.css, tests/conftest.py, and this README.
Setup help: Claude gave step-by-step VS Code, MySQL Shell and migration instructions and diagnosed the errors that came up (XGBoost "input stream corrupted", MySQL Shell JS vs SQL mode, MySQL error 1396).

What the AI itself verified: it ran the test suite in its sandbox (18 original tests passing before changes, 75 after), built the frontend with vite build, and smoke-tested the NLP, emergency and parser code on sample inputs. It fixed two issues it found while testing (the scope of "maybe", and the confidence threshold for "my belly hurts"). It could not run MySQL, a browser, live medical-source downloads, ChromaDB or Ollama.

What the developer verified or changed :

Ran the database migration on MySQL and confirmed with DESCRIBE predictions that the four new columns exist and existing data was kept.
Retrained the model locally to fix an XGBoost version mismatch.
Started the backend and frontend and exercised the app. (Add what you tried, for example: registered a user, submitted free text, confirmed an ambiguous symptom, saved, opened History and Reports, downloaded the PDF, triggered the emergency warning.)


Responsibility: All AI-generated code should be reviewed by the developer before submission; the developer can explain the main flow (nlp/extractor.py → services/analysis.py → model/ or rag/ → safety/emergency.py).

9. Review and suggestions for improvement

What is strong

Clear separation: the model, NLP, retrieval and safety are independent modules that can be tested and replaced separately.
The routing guarantee (unsupported symptoms never reach XGBoost) is enforced in code and by a test.
Honest data handling: no bundled medical text, real citations only, a fixed "not found" message, and no required keys.
The migration is additive and idempotent, and a test proves old records survive.

Weaknesses to be aware of

The model is the weakest part. It is trained on synthetic, hand-written profiles, so its scores are essentially a demonstration. Presenting them as anything more would be misleading.
NLP accuracy is unmeasured. The tests check behaviours, not accuracy on realistic data.
No rate limiting on /api/analyze. Each request can trigger an outbound call to MedlinePlus, which could be abused or hit that service's limits.
Privacy. The user's free text and full analysis are stored unencrypted, and there is no "delete my account and data" flow.
Safety rules are unreviewed by a clinician.
No browser or end-to-end tests, so UI regressions would be found by hand.

Suggested improvements, in priority order

Get real data or reframe. Replace the synthetic dataset with a properly licensed, clinically reviewed one, or keep the model clearly labelled as a demo. Add calibration and a held-out evaluation.
Evaluate the NLP. Write 100 to 200 labelled example sentences (including negations and typos) and report precision and recall. Use it to tune thresholds.
Add rate limiting and caching. Use Flask-Limiter on /api/analyze and the auth routes, and add a retrieval cache expiry so passages are refreshed periodically.
Harden auth. Move the token to an httpOnly cookie with CSRF protection, add password reset and email verification, and add an account/data deletion feature.
Clinical review of safety/emergency.py. Have a qualified clinician review and extend the rules, and add multilingual support.
Pin the model environment. Pin the XGBoost version in requirements.txt, or save the model in XGBoost's portable JSON format, so the artifact loads across machines.
Better retrieval. Add NHS and WHO ingestion at scale (with licence checks), use embeddings via ChromaDB for semantic search, and show a "last updated" date on every source.
Quality and delivery. Add Playwright browser tests, a GitHub Actions workflow running pytest and vite build, a Dockerfile / docker-compose with MySQL, and an accessibility audit (keyboard navigation, screen readers, contrast in dark mode).
Product features. Symptom timeline per user, trend charts on the dashboard, multilingual input, and a "share with my doctor" PDF option.