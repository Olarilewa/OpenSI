-- 0005: inbound requests from organizations/developers for OpenSI to evaluate their AI. Contains personal data: no client access at all (RLS on, all privileges revoked); the backend service role only.
CREATE TABLE service_requests (
  id bigserial PRIMARY KEY, name text NOT NULL, email text NOT NULL, organization text, requester_type text NOT NULL,
  system_description text NOT NULL, use_case text NOT NULL, evaluation_types jsonb NOT NULL, timeline text, budget_range text,
  authorized boolean NOT NULL CHECK (authorized), consent boolean NOT NULL CHECK (consent),
  status text NOT NULL DEFAULT 'new' CHECK (status IN ('new','contacted','scoping','accepted','declined','completed')),
  internal_note text, created_at timestamptz NOT NULL DEFAULT now());
ALTER TABLE service_requests ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON service_requests FROM anon, authenticated;
