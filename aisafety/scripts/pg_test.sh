#!/usr/bin/env bash
# Builds a FRESH PostgreSQL database from migrations (Supabase emulated by tests/pg/supabase_stub.sql), then runs the whole suite on it.
# Needs a local PostgreSQL and a superuser role "tester" (password "tester"). Usage: scripts/pg_test.sh
set -e
DB=opensi_py_$$
cp tests/pg/supabase_stub.sql migrations/*.sql /tmp/ 2>/dev/null; chmod 644 /tmp/*.sql
su postgres -c "psql -q -c 'CREATE DATABASE $DB'"
for f in supabase_stub 0001_core 0002_rls_hardening 0003_incidents_assessments 0004_backend_tables 0005_service_requests 0006_harm_rule; do su postgres -c "psql -v ON_ERROR_STOP=1 -q -d $DB -f /tmp/$f.sql"; done
export OPENSI_PG_DSN="host=localhost dbname=$DB user=tester password=tester"
export DATABASE_URL="postgresql+psycopg2://tester:tester@localhost/$DB"
python -m pytest -q "$@"
su postgres -c "psql -q -c 'DROP DATABASE $DB'"
