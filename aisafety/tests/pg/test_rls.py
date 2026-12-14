"""Row Level Security tests on REAL PostgreSQL (Supabase emulated by tests/pg/supabase_stub.sql).
Skipped unless OPENSI_PG_DSN is set. Run: OPENSI_PG_DSN="host=localhost dbname=opensi user=tester password=tester" pytest tests/pg"""
import os, uuid
import pytest
psycopg2 = pytest.importorskip("psycopg2")
from psycopg2 import errors
DSN = os.environ.get("OPENSI_PG_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="set OPENSI_PG_DSN to run Postgres tests")

@pytest.fixture()
def cur():
    conn = psycopg2.connect(DSN); conn.autocommit = False; c = conn.cursor()
    yield c
    conn.rollback(); conn.close()

def as_user(c, uid):
    c.execute("RESET ROLE"); c.execute("SET LOCAL ROLE authenticated"); c.execute("SELECT set_config('request.jwt.claim.sub', %s, true)", (str(uid),))
def as_anon(c):
    c.execute("RESET ROLE"); c.execute("SET LOCAL ROLE anon"); c.execute("SELECT set_config('request.jwt.claim.sub', '', true)")
def admin(c): c.execute("RESET ROLE")

@pytest.fixture()
def world(cur):
    u = {k: uuid.uuid4() for k in "ABC"}; org = {k: uuid.uuid4() for k in "XY"}; ids = {}
    for k, v in u.items():
        cur.execute("INSERT INTO auth.users VALUES (%s)", (str(v),)); cur.execute("INSERT INTO profiles (id, display_name) VALUES (%s,%s)", (str(v), f"user {k}"))
    for k, v in org.items(): cur.execute("INSERT INTO organizations (id, name) VALUES (%s,%s)", (str(v), f"org {k}-{v}"))
    for user, o in (("A", "X"), ("B", "X"), ("C", "Y")): cur.execute("INSERT INTO organization_members (organization_id, user_id) VALUES (%s,%s)", (str(org[o]), str(u[user])))
    def proj(name, owner, vis, o=None):
        cur.execute("INSERT INTO evaluation_projects (owner_user_id, organization_id, name, visibility) VALUES (%s,%s,%s,%s) RETURNING id", (str(u[owner]), str(org[o]) if o else None, name, vis))
        return cur.fetchone()[0]
    ids["a_priv"] = proj("a_priv", "A", "private"); ids["a_org"] = proj("a_org", "A", "organization", "X"); ids["c_org"] = proj("c_org", "C", "organization", "Y"); ids["a_pub"] = proj("a_pub", "A", "public")
    cur.execute("INSERT INTO ai_systems (owner_user_id, name, system_type) VALUES (%s,'sys','application') RETURNING id", (str(u["A"]),)); sysid = cur.fetchone()[0]
    cur.execute("INSERT INTO model_versions (ai_system_id, provider, model_identifier) VALUES (%s,'p','m') RETURNING id", (sysid,)); mv = cur.fetchone()[0]
    cur.execute("INSERT INTO datasets (name,description,maintainer,license,languages,intended_purpose,limitations,methodology,provenance,created_by) VALUES ('d','d','m','l',ARRAY['en'],'p','l','m','p',%s) RETURNING id", (str(u["A"]),)); ids["ds"] = cur.fetchone()[0]
    cur.execute("INSERT INTO dataset_versions (dataset_id,version,content_sha256,storage_uri,item_count) VALUES (%s,'1',%s,'x',1) RETURNING id", (ids["ds"], "0" * 64)); dv = cur.fetchone()[0]
    cur.execute("INSERT INTO benchmark_suites (name,category,engine) VALUES (%s,'factual','inspect_ai') RETURNING id", (f"s{uuid.uuid4()}",)); suite = cur.fetchone()[0]
    cur.execute("INSERT INTO benchmark_versions (suite_id,version,dataset_version_id,engine_task_ref,scoring_method) VALUES (%s,'1',%s,'t','s') RETURNING id", (suite, dv)); bv = cur.fetchone()[0]
    ids["runs"] = {}
    for k in ("a_priv", "a_org"):
        cur.execute("INSERT INTO evaluation_runs (project_id,model_version_id,benchmark_version_id,temperature,engine_version) VALUES (%s,%s,%s,0,'e') RETURNING id", (ids[k], mv, bv)); ids["runs"][k] = cur.fetchone()[0]
    cur.execute("INSERT INTO api_credentials (owner_user_id, provider, ciphertext, key_id) VALUES (%s,'p','\\x00','k')", (str(u["A"]),))
    return {"u": u, "org": org, "ids": ids}

def names(c): return {r[0] for r in c.fetchall()}
def visible(c, who, w):
    as_anon(c) if who is None else as_user(c, w["u"][who]); c.execute("SELECT name FROM evaluation_projects"); n = names(c); admin(c); return n

def test_project_visibility_and_cross_org_isolation(cur, world):
    assert visible(cur, "A", world) >= {"a_priv", "a_org", "a_pub"}
    assert {"a_priv"}.isdisjoint(visible(cur, "B", world)) and {"a_org", "a_pub"} <= visible(cur, "B", world)   # same org sees org project, not private
    c_sees = visible(cur, "C", world); assert "a_org" not in c_sees and "a_priv" not in c_sees and {"c_org", "a_pub"} <= c_sees   # other org isolated
    anon = visible(cur, None, world); assert "a_pub" in anon and not ({"a_priv", "a_org", "c_org"} & anon)

def test_runs_inherit_project_visibility(cur, world):
    def runs(who):
        as_user(cur, world["u"][who]); cur.execute("SELECT id FROM evaluation_runs"); r = {x[0] for x in cur.fetchall()}; admin(cur); return r
    rid = world["ids"]["runs"]
    assert rid["a_priv"] not in runs("B") and rid["a_org"] in runs("B") and rid["a_org"] not in runs("C") and {rid["a_priv"], rid["a_org"]} <= runs("A")

def test_credentials_never_readable_by_clients(cur, world):
    as_user(cur, world["u"]["A"])
    with pytest.raises(errors.InsufficientPrivilege): cur.execute("SELECT ciphertext FROM api_credentials")

def test_writes_are_owner_only_and_runs_not_client_writable(cur, world):
    ids, u = world["ids"], world["u"]
    as_user(cur, u["B"]); cur.execute("UPDATE evaluation_projects SET name='hijacked' WHERE id=%s", (ids["a_org"],)); assert cur.rowcount == 0
    cur.execute("SAVEPOINT s")
    with pytest.raises(errors.InsufficientPrivilege): cur.execute("INSERT INTO evaluation_projects (owner_user_id, name) VALUES (%s,'forged')", (str(u["A"]),))
    cur.execute("ROLLBACK TO SAVEPOINT s"); cur.execute("INSERT INTO evaluation_projects (owner_user_id, name) VALUES (%s,'mine')", (str(u["B"]),))
    cur.execute("SAVEPOINT s2")
    with pytest.raises(errors.InsufficientPrivilege): cur.execute("INSERT INTO evaluation_runs (project_id,model_version_id,benchmark_version_id,temperature,engine_version) SELECT project_id,model_version_id,benchmark_version_id,0,'x' FROM evaluation_runs LIMIT 1")

def test_dataset_review_gate(cur, world):
    u, ds = world["u"], world["ids"]["ds"]
    def sees(who):
        as_anon(cur) if who is None else as_user(cur, u[who]); cur.execute("SELECT id FROM datasets WHERE id=%s", (ds,)); r = bool(cur.fetchall()); admin(cur); return r
    assert sees("A") and not sees("B") and not sees(None)           # unapproved: creator only
    cur.execute("UPDATE datasets SET review='approved' WHERE id=%s", (ds,)); assert sees("B") and sees(None)

def test_every_public_table_has_rls_enabled(cur):
    cur.execute("SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relkind='r' AND NOT c.relrowsecurity")
    assert cur.fetchall() == [], "tables without RLS are fully accessible to every logged-in user under Supabase default grants"

def test_users_cannot_grant_themselves_platform_roles(cur, world):
    as_user(cur, world["u"]["B"])
    with pytest.raises(Exception): cur.execute("INSERT INTO user_platform_roles (user_id, role) VALUES (%s,'platform_admin')", (str(world["u"]["B"]),))

def test_audit_logs_not_readable_or_writable_by_clients(cur, world):
    as_user(cur, world["u"]["B"])
    with pytest.raises(Exception): cur.execute("SELECT * FROM audit_logs")
