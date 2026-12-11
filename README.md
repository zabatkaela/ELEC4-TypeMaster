# TypeMaster — Typing Speed and Accuracy Trainer

CS-27 · ELEC4 Python Case Study · Pangasinan State University · BSIT IV, SY 2026–2027.
A Python web application for practicing typing, measuring speed and accuracy, and monitoring class performance.

**Live URL:** [TypeMaster on Render](https://typemaster-psu.onrender.com). Local: http://127.0.0.1:5001. [Repository](https://github.com/zabatkaela/ELEC4-TypeMaster).

## 2. Problem, objectives and intended users
Students need repeatable typing exercises and actionable feedback; instructors need comparable class performance summaries. TypeMaster provides timed and untimed exercises, calculates scores consistently on the backend, tracks progress and character errors, and supports class enrollment and leaderboards. Intended users are students and instructors. It is a practice tool, not a proctored examination or standardized typing certification.

## 3. Features
- Student/instructor registration, login, role-specific dashboards, editable profiles and password change.
- 21 passages across beginner, intermediate and advanced difficulty; timed tests (15/30/60/120 seconds) and untimed practice.
- Server-side WPM and accuracy, final character mismatch analysis, saved history and Matplotlib charts.
- Instructor class creation, rename and deletion; student join/leave; comparable rankings and class aggregates.
- Dictionary lookup, logged six-stage processing pipeline, light/dark theme and password visibility.
- Public architecture and comparison pages; reusable fictional demo data.

| Engineered desktop | Engineered mobile |
|---|---|
| ![Engineered desktop](docs/screenshots/after/after_desktop.png) | ![Engineered mobile](docs/screenshots/after/after_mobile.png) |

The student dashboard summarizes timed attempts; the progress page filters the latest 100 matching attempts and shows the total separately. Class rankings use each student's best nonempty timed result at the selected difficulty/duration, sorted by WPM, accuracy and earliest result ID. Class enrollment shares name and historical/current timed performance with the instructor; class deletion preserves individual results. The student and instructor dashboards expose only authorized data. Personal bio is private; role/email are fixed; passwords are salted PBKDF2 hashes and password changes invalidate previous sessions. Theme is stored per browser.

**Post-presentation revisions:** monthly class rankings and analytics compare average WPM/accuracy for identical timed-test settings, using UTC months and current class membership. Both roles can view the monthly leaderboard; students with no matching tests are unranked. Long class, member, ranking and history lists use 10-record client-side pagination within existing API/history limits. The manual Pipeline button runs all six stages in a disposable SQLite database, without modifying actual scores. Vocabulary lookup lists distinct provider definitions with their parts of speech (additional meanings can be expanded) and includes pronunciation audio (HTTPS provider URL) and browser speech fallback when available.

**Learning and reporting enhancements:** the Progress page now gives rule-based practice recommendations and a keyboard heatmap using expected-character error counts (case combined, latest matching attempts). Class lists and rankings support search and sorting before pagination. Monthly analytics include top performers, most improved, largest decline and up to six months of comparable class averages (no tests shown as missing). Instructors can export the full selected monthly report as CSV or open a printable report. No schema changes are required.

## 4. Tech stack
| Layer | Technology |
|---|---|
| Backend | Python 3.11+; Windows demo tested on Python 3.14 |
| Web framework | Flask 3.1+ (local installation reported 3.1.3) |
| Data | SQLite via standard-library sqlite3 |
| Frontend | HTML, CSS, vanilla JavaScript, Jinja2; no Node.js backend |
| Charts | Matplotlib 3.10.8+ (local installation reported 3.11.2), Agg backend |
| Testing | Python unittest, unittest.mock, Flask test client |
| External service | Free Dictionary API via urllib |
| Hosting | Render Free, Singapore region, Python 3.14.10 and Gunicorn |

Direct Python dependencies are in [requirements.txt](requirements.txt). The local `pip freeze` output is [docs/installed-packages.txt](docs/installed-packages.txt), including transitive dependencies. The exact installed list depends on platform and Python version. Standard-library modules (sqlite3, json, hashlib, secrets, urllib, pathlib, unittest, collections, abc, time) require no separate pip installation.

## 5. System architecture
Open `/architecture` on the running system or [standalone architecture](docs/architecture.html). The page includes component statuses, build/deployment flow, processing stages and numbered runtime flows.

```mermaid
flowchart TD
 U[Student / Instructor] --> B[Browser / HTTPS delivery]
 B --> F[HTML CSS JavaScript Jinja2]
 F --> A[Flask routes and REST API]
 A --> S[Python domain services and processing pipeline]
 S --> D[(SQLite)]
 S --> M[Matplotlib PNG charts]
 A --> E[Dictionary client / external HTTPS API]
 M --> F
```

## 6. Processing pipeline
[Pipeline documentation](docs/pipeline.md) · `/pipeline` · `python -m pipeline.run`.

```mermaid
flowchart LR
 A[Acquire] --> B[Validate] --> C[Clean] --> D[Process] --> E[(Store)] --> F[Serve and visualize]
 B -->|Rejected| X[Rollback and failure log]
```

| Stage | Input | Output |
|---|---|---|
| Acquire | Session token, user, typed text | Owned session record and submission |
| Validate | Session and server time | Accepted elapsed time or validation exception |
| Clean | Typed text | Normalized line endings; spelling and case preserved |
| Process | Passage, typed text, seconds | Correct-character WPM, gross WPM, accuracy and error counts |
| Store | Computed result | SQLite result, character errors, finished session |
| Serve and visualize | Stored result | JSON-ready response, history and chart data |

`pipeline.runner.execute` invokes the six stage subclasses and records status, input/output counts, errors and milliseconds. Transactions roll back failed submissions. No ML model stage applies. CLI data uses a dedicated simulated account; logs are scoped to their owners.

## 7. Course topics map
| Required syllabus topic | Actual file and function / class | Usage |
|---|---|---|
| Variables, data types, comments, input | `routes/auth.py: register`; `services/typing_engine.py: TypingEngine.score` | Form input, variables, numeric/string validation, comments |
| Arithmetic `+ - * /` | `services/typing_engine.py: TypingEngine.score` | WPM, accuracy, correct/incorrect counts |
| Floor division `//` | `services/progress_charts.py: render_chart` | Chart tick interval |
| Modulo `%` | `scripts/seed.py: _account` | Rotate fictitious surnames |
| Exponentiation `**` | `pipeline/runner.py: execute` | Convert elapsed seconds into milliseconds using 10**3 |
| Strings, numbers, string methods | `services/accounts.py: AccountStore.register`; `pipeline/clean.py: Clean.run` | Normalize email/name and line endings |
| `if`, `if-else`, `if-elif-else` | `routes/profile.py: page`; `services/typing_engine.py: TypingEngine.score` | Route profile/password actions and count character matches |
| `for`, `while`, `break`, `continue` | `services/dictionary.py: _definition_paths, DictionaryService.lookup`; `services/classrooms.py: ClassroomStore.leaderboard` | Traverse definition branches, stop on first usable audio URL, evict cache entries, skip duplicate rankings |
| Lists, tuples, dictionaries | `services/analytics.py: ProgressAnalytics.report`; `pipeline/runner.py: STAGES, execute` | SQL result lists, stage tuple and structured reports |
| Functions, modules, sets | `pipeline/*.py: run`; `services/classrooms.py: ClassroomStore.leaderboard` | Modular stages and set-based ranking deduplication |
| Exceptions | `services/typing_engine.py: TypingError`; `services/accounts.py: AccountError, DuplicateEmail`; `services/dictionary.py: DictionaryError` | Domain validation and API failure handling |
| File input/output | `scripts/compare.py: baseline_function, main`; `routes/evidence.py: comparison, dimensions` | Read preserved source/PNG headers and write/read JSON comparison report |
| Recursion | `services/dictionary.py: _definition_paths` | Bounded depth-first search of nested entries → meanings → definitions, preserving entry metadata and skipping empty senses |
| `try-except-else-finally` | `pipeline/runner.py: execute` | Log stage success only on successful return, failures on exceptions, and elapsed time in both cases |
| Classes, objects, constructors, instance variables and methods | `services/accounts.py: AccountStore.__init__, register`; `models/user.py: User` | Domain and persistence objects |
| Protected/private attributes | `services/accounts.py: AccountStore._path`; `services/dictionary.py: DictionaryService.__cache` | Internal database path convention and name-mangled cache |
| Inheritance and polymorphism | `pipeline/base.py: PipelineStage`; `pipeline/runner.py: execute`; `pipeline/acquire.py: Acquire.run` and other stages | Shared abstract interface and overridden run methods |
| Git and GitHub | Repository branches, pull requests and commit history | Version control and reviewed contributions |

Recursion has a fixed maximum of two recursive calls because the dictionary response has three levels. It is used by the actual lookup endpoint, not a separate exercise. Existing typing scores are unchanged.

## 8. RESTful API
All JSON endpoints require an authenticated session. JSON mutations require `X-CSRF-Token` matching the current session. Examples below show illustrative response fields, not complete responses. Errors use `{ "error": "message" }` with appropriate 400, 401, 403, 404, 409 or 503 status.

| Method | Path | Description | Request body / query | Example response | Role |
|---|---|---|---|---|---|
| POST | `/api/typing-sessions` | Start test | `{"level":"beginner","mode":"timed","duration":30}` | 201 `{"id":"token","passage":"Text...","duration":30,"mode":"timed","level":"beginner"}` | Student |
| POST | `/api/typing-sessions/<token>/result` | Submit typed text | `{"typed":"hello"}` | 201 `{"id":1,"seconds":30,"wpm":2,"gross_wpm":2,"accuracy":100,"correct":5,"incorrect":0,"total":5,"errors":{}}` | Student, session owner |
| GET | `/api/test-results` | Recent own history | — | 200 `[]` or result records | Student |
| GET | `/api/progress` | Filtered personal analytics | `?mode=timed&level=beginner&duration=30` | 200 `{"summary":{"count":0,"total_matching":0,"average_wpm":null,"average_accuracy":null,"best_wpm":null},"history":[],"errors":[],"filters":{"mode":"timed","level":"beginner","duration":"30"}}` | Student |
| GET | `/api/classes` | List accessible classes | — | 200 `[{"id":1,"name":"Encoding","instructor":"Demo Teacher","member_count":1}]` (owner also receives code) | Both |
| POST | `/api/classes` | Create class | `{"name":"Encoding"}` | 201 `{"id":1,"name":"Encoding","code":"AB123456"}` | Instructor |
| PUT | `/api/classes/1` | Rename class | `{"name":"Encoding II"}` | 200 `{"id":1,"name":"Encoding II","code":"AB123456"}` | Owner |
| DELETE | `/api/classes/1` | Delete class | `{}` | 204, no body | Owner |
| POST | `/api/class-memberships` | Join by code | `{"code":"AB123456"}` | 201 `{"id":1,"name":"Encoding"}` | Student |
| DELETE | `/api/class-memberships/1` | Leave class | `{}` | 204, no body | Enrolled student |
| GET | `/api/classes/1/members` | Class member aggregates | — | 200 `[{"id":2,"name":"Demo Student","tests":1,"average_wpm":40,"average_accuracy":95}]` | Owner |
| GET | `/api/classes/1/leaderboard` | Comparable rankings | `?level=beginner&duration=30` | 200 `[{"rank":1,"student_id":2,"name":"Demo Student","wpm":40,"accuracy":95,"result_id":1}]` | Owner or enrolled student |
| GET | `/api/pipeline-runs/latest` | Own latest pipeline log | — | 200 `null` or `{"id":1,"status":"done","stages":[...],"source":"web","created_at":"..."}` | Both |
| GET | `/api/dictionary` | Vocabulary lookup | `?word=accuracy` | 200 `{"word":"accuracy","definition":"...","part_of_speech":"noun","cached":false,"source":"https://dictionaryapi.dev/"}` | Both |
| GET | `/api/classes/1/monthly` | Monthly comparable rankings and analytics | `?month=2026-12&level=beginner&duration=30` | 200 JSON with `students`, `summary`, `month`, `previous_month`, `history` | Owner or enrolled student |
| POST | `/api/pipeline-runs/simulate` | Run isolated six-stage sample pipeline | `{}` plus CSRF header | 200 JSON with `simulation`, `result`, `pipeline` | Both |

Private PNG charts are available at `/student/progress/charts/wpm.png`, `/student/progress/charts/accuracy.png`, and `/student/progress/charts/errors.png`. Registration, login and profile use CSRF-protected HTML forms, not JSON APIs. The public evidence routes are read-only.

The monthly CSV export (`GET /api/classes/<id>/monthly.csv`) and printable report (`GET /classes/<id>/monthly-report`) use the same month, level and duration filters. Only the class owner may export; the CSV contains the full monthly result, independent of the local search and page. Spreadsheet formula-like student names are neutralized. The personal progress API adds `coaching` data. Existing response fields are retained. Dictionary responses also include a `definitions` list of distinct senses and their parts of speech, plus optional `phonetic` and `audio_url` fields. The legacy single-definition field is retained for compatibility.

## 9. External APIs
[Free Dictionary API](https://dictionaryapi.dev/) — `https://api.dictionaryapi.dev/api/v2/entries/en/{word}`; no API key. Used for optional English word definitions, separate from scoring. The client uses a five-second timeout, a bounded 128-entry one-hour cache, validates words and caps response size. Missing definitions return 404; malformed/network/rate-limit responses return 503 with a safe message. Mocked tests exercise these cases. Source/license metadata are displayed when supplied. No payments or payment provider apply.

## 10. Installation and run (Windows PowerShell)
```powershell
git clone https://github.com/zabatkaela/ELEC4-TypeMaster.git
cd ELEC4-TypeMaster
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip list
.\.venv\Scripts\python.exe -m scripts.seed
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m pipeline.run
.\.venv\Scripts\python.exe app.py
```
Open http://127.0.0.1:5001. Stop with Ctrl+C. A POSIX shell may activate `.venv/bin/activate` and use `python` instead. No Node.js installation is needed. Do not run the baseline as the production app.

For a monthly comparison demonstration, run `python -m scripts.seed_monthly` after the normal seed (or use the virtual environment Python executable shown above). It adds up to 40 synthetic timed results to reserved sample accounts for the current and previous UTC month; repeat runs for the same months do not duplicate results. Existing real records are untouched. Render configuration runs this after the standard seed.

## 11. Environment variables
See [.env.example](.env.example). These variables must be exported in the shell or configured by the hosting platform; Flask does not automatically load this example file.

| Variable | Purpose | Local behavior |
|---|---|---|
| `SECRET_KEY` | Flask session signing secret | If unset, creates a local random `instance/.session_secret` |
| `COOKIE_SECURE` | Send session cookie only over HTTPS when set to `1` | `0` or unset for local HTTP; use `1` for public HTTPS |

Do not commit `.env`, the instance database or session secrets.

## 12. Database and sample data
Default SQLite: `instance/typemaster.db`. Schema is initialized by AccountStore, TypingStore and ClassroomStore; seed metadata is initialized by the seed script.

```mermaid
erDiagram
 USERS ||--o{ CLASSES : owns
 USERS ||--o{ CLASS_MEMBERS : joins
 CLASSES ||--o{ CLASS_MEMBERS : includes
 USERS ||--o{ TYPING_SESSIONS : starts
 USERS ||--o{ TEST_RESULTS : earns
 TYPING_SESSIONS ||--o| TEST_RESULTS : produces
 TEST_RESULTS ||--o{ CHARACTER_ERRORS : contains
 USERS ||--o{ PIPELINE_RUNS : logs
 USERS ||--o| SEED_ACCOUNTS : tracks
```

| Table | Main keys / fields | Verified local count at v1.5 |
|---|---|---:|
| users | id, unique email, password_hash, role, name, nickname, bio, auth_version | 43 |
| classes | id, instructor_id, name, unique code | 21 |
| class_members | class_id + student_id, joined_at | 40 |
| typing_sessions | id, user_id, level, mode, duration, passage, started, finished | 124 |
| test_results | id, unique session_id, user_id, WPM, accuracy, character counts | 124 |
| character_errors | result_id + character, count | 827 |
| pipeline_runs | id, user_id, status, stages JSON, source | 122 |
| seed_accounts | seed_key, unique user_id | 40 |

`python -m scripts.seed` generates 20 fictional student accounts and 20 fictional instructor accounts, 20 classes, 39 memberships and 120 simulated timed attempts through the actual pipeline on a fresh database. The counts above are the reported Windows database snapshot on November 28, 2026, before later CLI tests; they are not live-host counts. The passage bank is Python data (21 passages), not a table. Rerunning the seed produced zero new attempts. Existing unrelated records and passwords are preserved. No CSV import applies.

| Role | Sample users | Email | Initial demo password |
|---|---:|---|---|
| Student | 20 | `sample.student01@typemaster.test` | `SampleStudent01!` |
| Instructor | 20 | `sample.instructor01@typemaster.test` | `SampleInstructor01!` |

Accounts are numbered 01–20 for each role. These intentionally public demo credentials are not for real accounts. Use fictional data only on a public demo. Sample results are simulated, not measured student performance.

## 13. Testing
Revision verification: All 122 automated tests passed on Windows in 206.281 seconds. All 12 manual functionality checks passed.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```
Coverage includes validation, scoring, account security, class permissions, analytics and PNG generation, seed counts/idempotence, API status/JSON, mocked external API, baseline comparison, and all six pipeline stages (positive, negative, boundary and polymorphism). The final integrated Windows run passed 122 tests in 206.281 seconds; all six simulated pipeline stages completed without errors. All member test contributions are merged. The integrated test run recorded zero failures and zero errors.

[Saved test output](docs/test-results.txt) · [Comparison report](docs/comparison-results.json).

![Local unit test evidence](docs/screenshots/test_results.png)

## 14. Deployment

**Status: Live on Render Free.**

**Public URL:** [https://typemaster-psu.onrender.com](https://typemaster-psu.onrender.com)

- Repository branch: main.
- Configuration: [render.yaml](render.yaml).
- Runtime: Python 3.14.10, Singapore region.
- Build: `pip install -r requirements.txt`.
- Startup: `python -m scripts.seed`, `python -m scripts.seed_monthly`, random session secret generation, and Gunicorn serving `app:app`.
- Secure HTTPS cookies are enabled through `COOKIE_SECURE=1`.
- Matplotlib uses the Agg backend.
- The unreviewed AI baseline is not deployed as a working application.

Live verification covered registration, student and instructor login, typing scores, error analysis, progress charts, dictionary lookup, class operations, leaderboard, profile editing, pipeline display and evidence pages.

### Free hosting limitations

Render Free provides 750 instance hours per workspace each month and spins down after 15 minutes of inactivity. Cold starts may delay requests. SQLite is stored on an ephemeral filesystem, so new registrations, profile changes and typing records are lost on service restart, redeployment or spin-down.

The automatic seed script recreates 20 fictional students, 20 fictional instructors and sample typing records on a fresh database. It does not back up or restore user-created records. Use fictitious data only. Permanent production persistence is outside the current free deployment.

Open the website several minutes before the presentation and verify sample accounts. Monitor the workspace bandwidth and build-minute quotas. No paid database or paid instance is configured.

Reference: [Render Free Tier documentation](https://render.com/docs/free).

## 15. AI Slop vs. engineered comparison
Original preserved baseline: `ai-slop/app.py`; compare with `/compare`. Run `python -m scripts.compare` to reproduce nine identical scoring contracts. Original 3/9 passed; engineered 9/9 passed. This is a scoring-contract comparison, not an HTTP latency benchmark. Baseline source is unchanged.

| Before desktop | After desktop |
|---|---|
| ![Baseline desktop](docs/screenshots/before/before_desktop.png) | ![Engineered desktop](docs/screenshots/after/after_desktop.png) |

| Before mobile | After mobile |
|---|---|
| ![Baseline mobile](docs/screenshots/before/before_mobile.png) | ![Engineered mobile](docs/screenshots/after/after_mobile.png) |

![Comparative test output](docs/screenshots/comparison_test.png)

| Criterion | Original baseline | Engineered system |
|---|---|---|
| Code structure | Single Flask file, inline HTML/CSS/JS. | Separate routes, services, templates, static assets and pipeline modules. |
| Readability | One short scoring function mixed with UI and API. | Named stages and scoring service with focused responsibilities. |
| Validation | No type or positive-time check in scoring. | Explicit TypingError checks and session validation. |
| Error handling | Missing JSON keys or zero seconds can raise exceptions. | Validated requests, JSON errors, rollback and failure logs. |
| Security | Unauthenticated scoring endpoint, client-provided time. | Hashed passwords, roles, CSRF, server time and session ownership; not proctored anti-cheat. |
| Accessibility | Typing input label and live message exist; limited layout. | Semantic labels, keyboard focus, accessible theme/password controls; formal accessibility audit pending. |
| Responsiveness | Fixed padding and flex stats; phone clipping observed in original evidence. | Responsive CSS and wrapping grids; Before and after evidence is linked below. |
| Performance | Small, stateless scoring function. | SQLite indexes, bounded analytics and dictionary cache; no measured speed comparison. |
| Tests | No original test suite; 3/9 shared scoring contracts pass. | 9/9 shared scoring contracts pass; 122 integrated unit tests passed on Windows. |
| Documentation | Single starter and minimal run instructions. | README, pipeline diagram, architecture and reproducible comparison; structured project documentation. |


## 16. AI usage disclosure
ChatGPT was used to generate the initial baseline, assist with source code, UI design, test development, documentation and debugging. The concise baseline brief was: “Create a simple Python Flask typing speed and accuracy trainer with a timer, WPM and accuracy.” It was created in an ongoing project conversation, not an independently isolated fresh chat. The original code is preserved. The team runs the tests, checks actual behavior, reviews changes in GitHub and must be able to explain the code during defense. No AI-generated sample scores are represented as actual measured student performance. No other AI tools or optional skills are claimed without evidence.

## 17. Contributors
| Member | GitHub | Role / assigned responsibility |
|---|---|---|
| Kaela Ashley Nicole Zabat | [zabatkaela](https://github.com/zabatkaela) | Project lead, system development and documentation |
| Adrian Romeo Manangan | [adrianmanangan3-hash](https://github.com/adrianmanangan3-hash) | PR review and typing accuracy and character error unit tests |
| Aaron Daniel Legayo | [AaronDaniel30](https://github.com/AaronDaniel30) | Sample email and password credential validation unit tests |

Additional test contributor: [catinguelmikko](https://github.com/catinguelmikko) - Decimal rounding and space character error unit tests (PR #15).

[Repository contributors and commit history](https://github.com/zabatkaela/ELEC4-TypeMaster/graphs/contributors). Individual contributions are credited according to actual merged commits; task assignments do not establish completed work.

![GitHub contributors](docs/screenshots/github_contributers.png)
