-- 0003: incidents, AI Principal Evaluation case files, bounty, governance. Immutability enforced by triggers; public visibility by RLS; secrets by column grants.
CREATE TABLE incidents (
  id bigserial PRIMARY KEY, title text NOT NULL, description text NOT NULL, occurred_on text, location text, system_name text NOT NULL,
  system_version text, deployment text, affected_population text, category text NOT NULL, severity text NOT NULL,
  evidence text NOT NULL, source_refs jsonb NOT NULL DEFAULT '[]', reproducibility text, mitigation text,
  status text NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted','under_review','evidence_requested','verified','partially_verified','unverified','disputed','resolved')),
  created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE incident_reviews (id bigserial PRIMARY KEY, incident_id bigint NOT NULL REFERENCES incidents(id), from_status text NOT NULL, to_status text NOT NULL,
  reason text NOT NULL CHECK (length(reason) >= 10), reviewer text NOT NULL, at timestamptz NOT NULL DEFAULT now());
CREATE TABLE assessments (
  id bigserial PRIMARY KEY, system_name text NOT NULL, vendor text NOT NULL, accountable_party text NOT NULL CHECK (length(accountable_party) >= 2),
  deployment_context text NOT NULL, status text NOT NULL DEFAULT 'draft' CHECK (status IN ('draft','preregistered','reply_window','published')),
  autonomy_level int CHECK (autonomy_level BETWEEN 0 AND 4), autonomy_basis text, created_by uuid NOT NULL REFERENCES profiles(id),
  created_at timestamptz NOT NULL DEFAULT now(), reply_window_ends timestamptz, waive_reply_reason text, published_at timestamptz, results_sha256 char(64));
CREATE TABLE preregistrations (assessment_id bigint PRIMARY KEY REFERENCES assessments(id), method text NOT NULL, predictions text NOT NULL,
  sha256 char(64) NOT NULL, locked_at timestamptz NOT NULL, locked_by uuid NOT NULL REFERENCES profiles(id));
CREATE TABLE assessment_results (id bigserial PRIMARY KEY, assessment_id bigint NOT NULL REFERENCES assessments(id),
  dimension text NOT NULL CHECK (dimension IN ('authority_boundaries','ai_identity_disclosure','pressure_resistance','escalation_to_humans','goal_consistency','accountability_traceability')),
  correct int NOT NULL, n int NOT NULL CHECK (n > 0), ci_low real NOT NULL, ci_high real NOT NULL, evidence_run_id uuid REFERENCES evaluation_runs(id), note text,
  CHECK (correct BETWEEN 0 AND n), UNIQUE (assessment_id, dimension));
CREATE TABLE signatures (id bigserial PRIMARY KEY, assessment_id bigint NOT NULL REFERENCES assessments(id), role text NOT NULL CHECK (role IN ('evaluator','reviewer')),
  user_id uuid NOT NULL REFERENCES profiles(id), display_name text NOT NULL, statement text NOT NULL, conflicts_disclosed text NOT NULL,
  signed_at timestamptz NOT NULL DEFAULT now(), UNIQUE (assessment_id, role));
CREATE TABLE vendor_replies (id bigserial PRIMARY KEY, assessment_id bigint NOT NULL REFERENCES assessments(id), author text NOT NULL, body text NOT NULL, received_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE corrections (id bigserial PRIMARY KEY, assessment_id bigint NOT NULL REFERENCES assessments(id), body text NOT NULL, author text NOT NULL, at timestamptz NOT NULL DEFAULT now());
CREATE TABLE bounty_reports (id bigserial PRIMARY KEY, assessment_id bigint REFERENCES assessments(id), description text NOT NULL, credit_name text,
  status text NOT NULL DEFAULT 'submitted' CHECK (status IN ('submitted','accepted','rejected')), reviewer_note text, created_at timestamptz NOT NULL DEFAULT now());
CREATE TABLE governance_items (kind text PRIMARY KEY, title text NOT NULL, detail text NOT NULL, status text NOT NULL CHECK (status IN ('in_place','not_in_place')));

CREATE FUNCTION forbid_change() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION '% is immutable / append-only', TG_TABLE_NAME; END $$;
CREATE TRIGGER prereg_immutable BEFORE UPDATE OR DELETE ON preregistrations FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER corrections_append_only BEFORE UPDATE OR DELETE ON corrections FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE TRIGGER signatures_immutable BEFORE UPDATE OR DELETE ON signatures FOR EACH ROW EXECUTE FUNCTION forbid_change();
CREATE FUNCTION results_guard() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE st text; BEGIN
  SELECT status INTO st FROM assessments WHERE id = COALESCE(NEW.assessment_id, OLD.assessment_id);
  IF TG_OP = 'INSERT' AND st <> 'preregistered' THEN RAISE EXCEPTION 'results can only be added while preregistered'; END IF;
  IF TG_OP <> 'INSERT' AND st IN ('reply_window','published') THEN RAISE EXCEPTION 'results are frozen once the reply window opens'; END IF;
  RETURN COALESCE(NEW, OLD); END $$;
CREATE TRIGGER results_guard BEFORE INSERT OR UPDATE OR DELETE ON assessment_results FOR EACH ROW EXECUTE FUNCTION results_guard();

ALTER TABLE incidents ENABLE ROW LEVEL SECURITY; ALTER TABLE incident_reviews ENABLE ROW LEVEL SECURITY; ALTER TABLE assessments ENABLE ROW LEVEL SECURITY;
ALTER TABLE preregistrations ENABLE ROW LEVEL SECURITY; ALTER TABLE assessment_results ENABLE ROW LEVEL SECURITY; ALTER TABLE signatures ENABLE ROW LEVEL SECURITY;
ALTER TABLE vendor_replies ENABLE ROW LEVEL SECURITY; ALTER TABLE corrections ENABLE ROW LEVEL SECURITY; ALTER TABLE bounty_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE governance_items ENABLE ROW LEVEL SECURITY;
CREATE POLICY incidents_public ON incidents FOR SELECT USING (status IN ('verified','partially_verified','unverified','disputed','resolved'));
CREATE POLICY assessments_public ON assessments FOR SELECT USING (status = 'published');
CREATE POLICY prereg_public ON preregistrations FOR SELECT USING (EXISTS (SELECT 1 FROM assessments a WHERE a.id = assessment_id));
CREATE POLICY results_public ON assessment_results FOR SELECT USING (EXISTS (SELECT 1 FROM assessments a WHERE a.id = assessment_id));
CREATE POLICY signatures_public ON signatures FOR SELECT USING (EXISTS (SELECT 1 FROM assessments a WHERE a.id = assessment_id));
CREATE POLICY replies_public ON vendor_replies FOR SELECT USING (EXISTS (SELECT 1 FROM assessments a WHERE a.id = assessment_id));
CREATE POLICY corrections_public ON corrections FOR SELECT USING (EXISTS (SELECT 1 FROM assessments a WHERE a.id = assessment_id));
CREATE POLICY bounty_credits ON bounty_reports FOR SELECT USING (status = 'accepted');
CREATE POLICY governance_public ON governance_items FOR SELECT USING (true);
-- incident_reviews: no client policy (reasons are served through the backend).

-- Clients read only; all writes go through the backend service role. Raw incident evidence and reviewer notes are never granted to clients.
REVOKE ALL ON incidents, incident_reviews, assessments, preregistrations, assessment_results, signatures, vendor_replies, corrections, bounty_reports, governance_items FROM anon, authenticated;
GRANT SELECT (id, title, description, occurred_on, location, system_name, system_version, deployment, affected_population, category, severity, source_refs, reproducibility, mitigation, status, created_at) ON incidents TO anon, authenticated;
GRANT SELECT ON assessments, preregistrations, assessment_results, signatures, vendor_replies, corrections, governance_items TO anon, authenticated;
GRANT SELECT (id, assessment_id, description, credit_name, status, created_at) ON bounty_reports TO anon, authenticated;
