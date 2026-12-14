-- 0004: tables the FastAPI backend needs on PostgreSQL. stored_runs holds published/private evaluation result documents (the strict
-- evaluation_runs table from 0001 remains for the future web workbench). No client policy: reads go through the backend.
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS actor text;
ALTER TABLE governance_items ADD COLUMN IF NOT EXISTS position int NOT NULL DEFAULT 0;
CREATE TABLE stored_runs (id bigserial PRIMARY KEY, system_name text NOT NULL, task text NOT NULL, model text NOT NULL, status text NOT NULL,
  result jsonb NOT NULL, visibility text NOT NULL DEFAULT 'private' CHECK (visibility IN ('private','public')), created_at timestamptz NOT NULL DEFAULT now());
ALTER TABLE stored_runs ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON stored_runs FROM anon, authenticated;
