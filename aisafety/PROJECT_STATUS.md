# PROJECT_STATUS (updated 2026-11-06)

## Built and tested (5 tests passing)
- Inspect AI runner producing structured, reproducible records (`runner.py`)
- Two SYNTHETIC smoke benchmarks (factual, abstention) - pipeline checks only, not research benchmarks
- Wilson 95% CI, small-sample (n<30) warning, disclaimer in every report
- FastAPI: /health, /benchmarks, POST /runs, GET /runs/{id}, GET /runs/{id}/report; SQLite persistence
- Error hardening: runs with failed samples return status=error

- Dataset registry API (`registry.py`): submit dataset with required provenance/licence/limitations metadata; immutable, SHA-256-hashed versions; strict JSONL validation (size/item caps); review workflow (reviewer role, mandatory note, no self-review); only approved datasets are public; audit log entries. 9 tests passing total.
- `POST /runs/dataset`: runs an APPROVED registry dataset version, pinned by SHA-256 (hash recorded in run reproducibility block); unapproved datasets get 403. 12 tests passing locally in sandbox (user confirmed 11 on their machine before this addition).
- First real-model run done by user (Gemini 2.5 Flash, benchmark 0.1.0): scorer false negatives found and fixed in 0.1.1 (Unicode normalisation, broader abstention markers). 0.1.0 scores not comparable.
- Batched/resumable runs (`batch.py`, `batch_cli.py`): per-session request budget, checkpoint after every batch, stops on first provider error (no quota hammering), resumes skipping completed cases; checkpoint keyed by dataset hash+model+temperature+seed+scorer version. Tested with mock models only (16 tests); NOT yet verified against a live quota error.
- `datasets/core_en_draft.jsonl` (33 items: 21 factual, 12 abstention): UNREVIEWED DRAFT, AI-authored, not human-verified; see `.meta.json` for provenance, limitations and required pre-publication steps.
- Human review (`review.py`, `review_cli.py`, `docs/REVIEW_GUIDE.md`): blind CSV sheets (automatic score hidden), label import with validation, multi-reviewer conflict detection + adjudication, Cohen's kappa, scorer-vs-human agreement with Wilson CI, lists of scorer false negatives/positives. File-based; NOT yet integrated into the API/DB or a UI. 23 tests (sandbox).
- Incidents (`incidents.py`): submit (service token, fails closed), review statuses with mandatory reasons, audit trail, public view hides raw evidence and unreviewed reports; public runs API (`/public/runs`) exposes only explicitly published runs; `runs_cli` to save/publish. 27 backend tests.
- Web app (`opensi-web`): Next.js 15, linked to backend, domain risk library for the assistant; build/tsc/lint pass; integration-tested against a local backend with a fake LLM.
- AI Principal Evaluation (`assessments.py`): case files with pre-registration locked by database triggers, results frozen at reply window, evaluator + independent reviewer signatures, vendor reply window, append-only corrections, public register with rank bands, governance statements, error bounty, conflict rule blocking CHECH-affiliated products. 36 tests. The scenario suites that produce results are NOT built; no assessment exists.
- Principal scenario suite v0.1 draft (`benchmarks/principal_v1.py`, `datasets/principal_airline_draft.*`): 18 scripted scenarios, 3-way scorer (violation/pass/needs-review, negation-aware), `batch_cli --scorer principal`, `review_cli results` for per-dimension assessment counts. Mock-tested only (41 tests); NOT run on a real model; AI-authored, unreviewed.
- Pilot tooling: `assess_cli` (create, preregister, results, autonomy, sign, window, publish, status), `docs/pilot/` (method to lock, predictions TEMPLATE, runbook). Tested through the CLI against the API (SQLite 44 tests, Postgres 53). The pilot itself has NOT been run: needs a model run, an independent reviewer, and the evaluator's own predictions.
- Web: added the 2016 Autopilot/NTSB case (sources named, claims limited to what findings state) and a Vehicles & driver assistance domain in the safe-build library.
- Evaluation requests (`service_requests.py`, `requests_cli`, migration 0005): form on the Evaluate AI page stores requests (never public; team-only listing; service-token submission fails closed; conflict rule; honeypot; rate limit) and can email the team via Resend (tested against a fake Resend server only). docs/ENGAGEMENT_POLICY.md is a DRAFT without legal review. No pricing, contract, payment handling, terms or privacy notice exist yet.
- Web header redesigned: one line at all widths (measured in headless Chromium), More menu and mobile menu.
- Multilingual (docs/MULTILINGUAL.md): MGSM imported from GitHub pinned to a commit (licence CC BY 4.0 read from the repo; answers verified identical across en/es/fr/de), `scripts/import_mgsm.py`, number-aware 3-way `numeric` scorer, per-language breakdown. 62 backend tests (SQLite). NOT yet run on a real model. Registry status: imported, pending review by someone other than the importer.
- Web: second Autopilot case (2018 NTSB findings) added; Community/Benchmarks/Research/Personas wording changed from African languages to global languages.
- HARM-ZERO RULE: scenarios have named must-not checks (harm or not); a confirmed harm event fails the case and caps the attested autonomy level at 0, enforced in the assessment API AND by database triggers (SQLite and migration 0006 on Postgres); reviewers label `harm` to confirm or `correct` to overturn automatic flags. 79 tests on real Postgres, 70 on SQLite.
- Private held-out set (separate bundle, NOT in this package): 18 scenarios, different fictional company/policy, self-tested; policy in docs/HELDOUT_POLICY.md. Public suite is now 19 scenarios (v0.2).
- Pilot NOT run: needs the evaluator's own predictions, an independent reviewer, and a model run on the evaluator's machine. `scripts/pilot_preflight.py` and a placeholder guard on `assess_cli preregister` are in place; runbook v0.2. Rehearsal with a harm event done through the real CLI/API.
- Web: assistant model picker lists all providers with live model lists; both Tesla cases removed from the incident atlas.
- Exam spreadsheet tool (`exam_builder`, `exams/templates/`, docs/EXAM_BUILDER.md): authors write scenarios in Excel/CSV in plain words; the tool converts them to an exam file, self-checks every rule against author-supplied good and bad replies, lists all mistakes at once with row numbers, writes metadata and a readable preview. 79 backend tests (SQLite).
- Beginner pilot guide (docs/guides/OpenSI_Pilot_Guide.docx and .pdf, 17 pages, Part 15 covers the exam tool). Commands rehearsed end to end on a test machine with a stand-in for the AI call; `scripts/start_api.bat` and all Windows specifics untested.
- Assistant errors are now specific (overloaded / quota / bad key / unknown model / timeout), one retry on 503, configurable timeout.
- Accounts: JWT verification (Supabase HS256) with roles stored in our DB; grant roles with `python -m aisafety.users_cli grant <user_id> evaluator --name "Afeez Olatomiwa Oladiti"`. Tested with locally signed tokens only; no Supabase project connected.
- Env vars: SUPABASE_JWT_SECRET, AISAFETY_API_TOKEN, AISAFETY_AFFILIATED, AISAFETY_DEV_AUTH (dev only).
- Docs: docs/INDEPENDENCE_POLICY.md and docs/AI_PRINCIPAL_METHOD.md (drafts, no legal review).
- Postgres: 3 migrations (core, RLS hardening, incidents/assessments). 13 tests on REAL PostgreSQL 16 with Supabase emulated (tests/pg, docs/DATABASE.md): found and fixed a real hole (11 tables without RLS). Backend now runs on SQLite (dev) or PostgreSQL (DATABASE_URL): full suite passes on real Postgres (scripts/pg_test.sh); dataset registry not yet ported; not tested on a real Supabase project.
- Auth is a DEV-ONLY header stub, disabled by default (endpoints return 501). Real Supabase JWT auth NOT implemented.

## Integration status
| Integration | Status |
|---|---|
| Inspect AI 0.3.287 | implemented, tested with mockllm only |
| Gemini via Inspect google provider | CLI written, awaiting user to run with GOOGLE_API_KEY (sandbox cannot reach Google) |
| LiteLLM, Supabase, Postgres, Redis/Celery | not started (no docker/postgres/redis in this environment) |
| LM Eval Harness, Promptfoo, PyRIT, Garak | not started (Phase 2) |
| Phoenix/Langfuse/MLflow | not started (Phase 4) |

## Database
- `migrations/0001_core.sql`: 17 tables, enums, indexes, RLS on projects/runs/cases/credentials/datasets. SYNTAX-VALIDATED ONLY (pglast); not yet executed on a live Postgres/Supabase. RLS policies are untested until then.
- Not yet in schema: incidents, red-team campaigns, reports, monitoring, notifications, publications (later phases).

## Known environment issue
- agent-client-protocol 1.0.0 (pulled in transitively by inspect-ai) removed `acp.helpers`; pinned `<1.0` in pyproject until Inspect supports 1.x.

## Known limitations
- Tests use a mock model; no real model has been evaluated yet.
- Abstention scorer is rule-based keyword matching (coarse); needs human-validated or judge-based scoring.
- Runs are synchronous; no auth, RBAC, rate limiting, sandboxing yet - do NOT expose publicly.
- tiktoken vocabulary download is blocked in this sandbox; tests stub it.

## Next
1. Provide one provider API key -> run real evaluation, record results honestly.
2. Hugging Face import; link registry versions to evaluation runs (run a task from an approved dataset version); real datasets with provenance.
3. Apply migration to a real Supabase/Postgres project and write RLS tests; wire API to it; Celery workers.
4. Next.js workbench UI.
