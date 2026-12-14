-- 0002_rls_hardening: default-deny. Found by tests/pg/test_rls.py on real PostgreSQL: 0001 left 11 tables without RLS, so under Supabase's
-- default grants any signed-in user could read or write them (including granting themselves platform roles).
CREATE OR REPLACE FUNCTION is_org_member(org uuid) RETURNS boolean LANGUAGE sql STABLE SECURITY DEFINER SET search_path = public AS
$$ SELECT EXISTS (SELECT 1 FROM organization_members WHERE organization_id = org AND user_id = auth.uid()) $$;

ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_platform_roles ENABLE ROW LEVEL SECURITY;
ALTER TABLE organizations ENABLE ROW LEVEL SECURITY;
ALTER TABLE organization_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE ai_systems ENABLE ROW LEVEL SECURITY;
ALTER TABLE model_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE dataset_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE benchmark_suites ENABLE ROW LEVEL SECURITY;
ALTER TABLE benchmark_versions ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY;

-- Read policies only. All writes to these tables go through the backend (service role), never directly from clients.
CREATE POLICY profiles_self ON profiles FOR SELECT USING (id = auth.uid());
CREATE POLICY roles_self ON user_platform_roles FOR SELECT USING (user_id = auth.uid());
CREATE POLICY orgs_member ON organizations FOR SELECT USING (is_org_member(id));
CREATE POLICY org_members_member ON organization_members FOR SELECT USING (is_org_member(organization_id));
CREATE POLICY systems_visible ON ai_systems FOR SELECT USING (owner_user_id = auth.uid() OR (owner_org_id IS NOT NULL AND is_org_member(owner_org_id)));
CREATE POLICY model_versions_visible ON model_versions FOR SELECT USING (EXISTS (SELECT 1 FROM ai_systems s WHERE s.id = ai_system_id));
CREATE POLICY dataset_versions_visible ON dataset_versions FOR SELECT USING (EXISTS (SELECT 1 FROM datasets d WHERE d.id = dataset_id));
CREATE POLICY suites_public ON benchmark_suites FOR SELECT USING (true);
CREATE POLICY benchmark_versions_visible ON benchmark_versions FOR SELECT USING (EXISTS (SELECT 1 FROM dataset_versions v WHERE v.id = dataset_version_id));
-- audit_logs: no client policy at all.

-- Defence in depth: clients get no write privileges where no write policy exists, and no access to audit logs.
REVOKE INSERT, UPDATE, DELETE ON profiles, user_platform_roles, organizations, organization_members, ai_systems, model_versions,
  dataset_versions, benchmark_suites, benchmark_versions, evaluation_runs, evaluation_cases, datasets FROM anon, authenticated;
REVOKE ALL ON audit_logs FROM anon, authenticated;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM anon;
GRANT SELECT ON evaluation_projects, datasets, benchmark_suites, evaluation_runs, evaluation_cases, dataset_versions, benchmark_versions TO anon;
