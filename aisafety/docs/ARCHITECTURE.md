# Architecture (Phase 0 summary)

Orchestration layer (`aisafety.runner`) drives evaluation engines behind one interface; Inspect AI is the first engine.
Engines to add behind the same interface: LM Eval Harness, Promptfoo, PyRIT, Garak (Phase 2).

| Layer | MVP (built) | Production target |
|---|---|---|
| API | FastAPI, synchronous runs | FastAPI + Celery/Redis workers, sandboxed |
| DB | SQLite via SQLAlchemy | PostgreSQL/Supabase, RLS, migrations |
| Providers | Inspect model providers (env-var credentials) | LiteLLM adapters, encrypted per-user keys |
| Reports | Markdown + JSON | + PDF, CSV, comparison reports |
| Frontend | none yet | Next.js/TypeScript/Tailwind |

Design rules enforced in code/tests: errored runs never report success; every run records model, temperature, seed,
Inspect version, benchmark version and dataset hash; every report carries a not-a-certification disclaimer and
small-sample warning; API keys never travel in request bodies.

Decisions pending human input: license (Apache-2.0 vs AGPL trade-off), hosting, Supabase project, provider credentials.
