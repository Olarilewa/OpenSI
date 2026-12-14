# Database and access-control testing

Migrations (apply in order): `0001_core.sql`, `0002_rls_hardening.sql`, `0003_incidents_assessments.sql`.

## What has been verified, and how
`tests/pg/` runs against **real PostgreSQL 16** (13 tests). Supabase is *emulated* by `tests/pg/supabase_stub.sql` (roles anon/authenticated, `auth.uid()`, default grants); it is not Supabase itself, so re-run these tests on a real Supabase project before trusting them there.
Verified: private/organization/public project visibility; cross-organization isolation; runs inherit project visibility; API credentials unreadable by clients; owner-only writes; dataset review gate; every public table has RLS; users cannot grant themselves roles; audit logs unreadable; incident evidence never exposed (column grants); pre-registration, signatures and corrections immutable (triggers, even for superusers); results only while preregistered and frozen afterwards; check constraints; client writes blocked.
Finding: the tests exposed that migration 0001 left 11 tables without RLS (any signed-in user could have granted themselves platform roles). Fixed in 0002.

## Run
```bash
sudo -u postgres psql -c "CREATE DATABASE opensi_test"
for f in tests/pg/supabase_stub.sql migrations/000*.sql; do sudo -u postgres psql -v ON_ERROR_STOP=1 -d opensi_test -f $f; done
OPENSI_PG_DSN="host=localhost dbname=opensi_test user=<superuser> password=<pw>" pytest tests/pg
```

## Backend on PostgreSQL
Set `DATABASE_URL=postgresql+psycopg2://user:pw@host/db` (default is SQLite for development). On PostgreSQL the schema comes only from `migrations/` (0001 to 0004); the app never creates tables. `scripts/pg_test.sh` builds a fresh database and runs the WHOLE backend suite on it (51 tests pass, 4 skipped). Also verified end to end: API on Postgres plus the web app through an assessment lifecycle (including a database-level rejection of a tamper attempt on a locked plan) and the incident flow.
Row Level Security protects direct client access (Supabase PostgREST). The backend uses a service role that bypasses RLS, so its own authorization checks matter and are tested separately.

## Not yet done
- The dataset registry and run-from-dataset endpoints are SQLite-only (return 501 on PostgreSQL).
- User ids are UUIDs on PostgreSQL: profiles must exist (Supabase creates them at signup; `users_cli` grants roles).
- Supabase itself has not been connected: auth is tested with locally signed tokens, RLS with an emulated Supabase.
