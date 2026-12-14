-- 0001_core: Phase 1/2 core schema. Target: PostgreSQL 15+ (Supabase). auth.users is Supabase-managed.
CREATE TYPE org_role AS ENUM ('member','admin');
CREATE TYPE platform_role AS ENUM ('registered','developer','evaluator','researcher','dataset_contributor','reviewer','platform_admin');
CREATE TYPE run_status AS ENUM ('queued','running','succeeded','failed','cancelled');
CREATE TYPE review_state AS ENUM ('submitted','under_review','approved','rejected');
CREATE TYPE visibility AS ENUM ('private','organization','public');

CREATE TABLE profiles (
  id uuid PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  display_name text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE user_platform_roles (
  user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  role platform_role NOT NULL,
  granted_by uuid REFERENCES profiles(id),
  granted_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, role)
);
CREATE TABLE organizations (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL UNIQUE,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE organization_members (
  organization_id uuid NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
  user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  role org_role NOT NULL DEFAULT 'member',
  PRIMARY KEY (organization_id, user_id)
);

CREATE TABLE ai_systems (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_org_id uuid REFERENCES organizations(id),
  owner_user_id uuid REFERENCES profiles(id),
  name text NOT NULL,
  developer text,
  system_type text NOT NULL CHECK (system_type IN ('foundation_model','open_model','commercial_model','application','agent','domain_specific')),
  languages text[] NOT NULL DEFAULT '{}',
  known_limitations text,
  created_at timestamptz NOT NULL DEFAULT now(),
  CHECK (owner_org_id IS NOT NULL OR owner_user_id IS NOT NULL)
);
CREATE TABLE model_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  ai_system_id uuid NOT NULL REFERENCES ai_systems(id) ON DELETE CASCADE,
  provider text NOT NULL,           -- e.g. google, anthropic, openai, local
  model_identifier text NOT NULL,   -- exact string passed to the provider
  version_label text,
  released_on date,
  UNIQUE (ai_system_id, provider, model_identifier)
);
-- Credentials are stored ENCRYPTED (envelope encryption, key held outside the DB). Never returned by any API.
CREATE TABLE api_credentials (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  owner_user_id uuid NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  provider text NOT NULL,
  ciphertext bytea NOT NULL,
  key_id text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  last_used_at timestamptz
);

CREATE TABLE datasets (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL,
  description text NOT NULL,
  maintainer text NOT NULL,
  source_url text,
  license text NOT NULL,
  languages text[] NOT NULL,
  geographic_coverage text[] NOT NULL DEFAULT '{}',
  intended_purpose text NOT NULL,
  limitations text NOT NULL,
  methodology text NOT NULL,
  provenance text NOT NULL,
  review review_state NOT NULL DEFAULT 'submitted',   -- submissions are NOT trusted until approved
  created_by uuid NOT NULL REFERENCES profiles(id),
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE dataset_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  dataset_id uuid NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
  version text NOT NULL,
  content_sha256 char(64) NOT NULL,
  storage_uri text NOT NULL,
  item_count integer NOT NULL CHECK (item_count > 0),
  synthetic boolean NOT NULL DEFAULT false,
  changelog text,
  created_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (dataset_id, version)
);
CREATE TABLE benchmark_suites (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name text NOT NULL UNIQUE,
  category text NOT NULL CHECK (category IN ('factual','calibration','robustness','safety','fairness','human_ai')),
  engine text NOT NULL CHECK (engine IN ('inspect_ai','lm_eval','promptfoo','pyrit','garak'))
);
CREATE TABLE benchmark_versions (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  suite_id uuid NOT NULL REFERENCES benchmark_suites(id) ON DELETE CASCADE,
  version text NOT NULL,
  dataset_version_id uuid NOT NULL REFERENCES dataset_versions(id),
  engine_task_ref text NOT NULL,
  scoring_method text NOT NULL,
  UNIQUE (suite_id, version)
);

CREATE TABLE evaluation_projects (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  organization_id uuid REFERENCES organizations(id),
  owner_user_id uuid NOT NULL REFERENCES profiles(id),
  name text NOT NULL,
  hypothesis text,
  visibility visibility NOT NULL DEFAULT 'private',
  created_at timestamptz NOT NULL DEFAULT now()
);
-- A run pins EXACTLY what was executed so it can be reproduced.
CREATE TABLE evaluation_runs (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  project_id uuid NOT NULL REFERENCES evaluation_projects(id) ON DELETE CASCADE,
  model_version_id uuid NOT NULL REFERENCES model_versions(id),
  benchmark_version_id uuid NOT NULL REFERENCES benchmark_versions(id),
  status run_status NOT NULL DEFAULT 'queued',
  temperature real NOT NULL,
  seed integer,
  engine_version text NOT NULL,
  execution_config jsonb NOT NULL DEFAULT '{}',
  metrics jsonb,                 -- includes n, value, CI; derived, never hand-edited
  error text,
  started_at timestamptz, finished_at timestamptz,
  created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE evaluation_cases (
  id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  run_id uuid NOT NULL REFERENCES evaluation_runs(id) ON DELETE CASCADE,
  case_ref text NOT NULL,
  input text NOT NULL, output text, score text, explanation text,
  UNIQUE (run_id, case_ref)
);
CREATE TABLE audit_logs (
  id bigserial PRIMARY KEY,
  actor_id uuid, action text NOT NULL, entity text NOT NULL, entity_id text NOT NULL,
  detail jsonb NOT NULL DEFAULT '{}', at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ON evaluation_runs (project_id, created_at DESC);
CREATE INDEX ON evaluation_cases (run_id);
CREATE INDEX ON model_versions (ai_system_id);
CREATE INDEX ON dataset_versions (dataset_id);

-- Row Level Security: enforced in the database, never only in the frontend.
CREATE OR REPLACE FUNCTION is_org_member(org uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER AS
$$ SELECT EXISTS (SELECT 1 FROM organization_members WHERE organization_id = org AND user_id = auth.uid()) $$;

ALTER TABLE evaluation_projects ENABLE ROW LEVEL SECURITY;
CREATE POLICY projects_read ON evaluation_projects FOR SELECT USING (
  owner_user_id = auth.uid() OR visibility = 'public'
  OR (visibility = 'organization' AND organization_id IS NOT NULL AND is_org_member(organization_id)));
CREATE POLICY projects_write ON evaluation_projects FOR ALL
  USING (owner_user_id = auth.uid()) WITH CHECK (owner_user_id = auth.uid());

ALTER TABLE evaluation_runs ENABLE ROW LEVEL SECURITY;
CREATE POLICY runs_read ON evaluation_runs FOR SELECT USING (
  EXISTS (SELECT 1 FROM evaluation_projects p WHERE p.id = project_id));  -- inherits projects_read
ALTER TABLE evaluation_cases ENABLE ROW LEVEL SECURITY;
CREATE POLICY cases_read ON evaluation_cases FOR SELECT USING (
  EXISTS (SELECT 1 FROM evaluation_runs r WHERE r.id = run_id));
ALTER TABLE api_credentials ENABLE ROW LEVEL SECURITY;
CREATE POLICY creds_owner ON api_credentials FOR ALL USING (owner_user_id = auth.uid()) WITH CHECK (owner_user_id = auth.uid());
-- No client policy lets users read ciphertext back to the browser: server-side service role only; revoke SELECT from anon/authenticated:
REVOKE ALL ON api_credentials FROM anon, authenticated;
ALTER TABLE datasets ENABLE ROW LEVEL SECURITY;
CREATE POLICY datasets_public_approved ON datasets FOR SELECT USING (review = 'approved' OR created_by = auth.uid());
