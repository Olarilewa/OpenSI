"""Immutability, visibility and secrecy guarantees of incidents / assessments on REAL PostgreSQL. Run with OPENSI_PG_DSN set."""
import os, uuid
import pytest
psycopg2 = pytest.importorskip("psycopg2")
from psycopg2 import errors
DSN = os.environ.get("OPENSI_PG_DSN")
pytestmark = pytest.mark.skipif(not DSN, reason="set OPENSI_PG_DSN to run Postgres tests")
H = "a" * 64

@pytest.fixture()
def cur():
    conn = psycopg2.connect(DSN); c = conn.cursor(); yield c; conn.rollback(); conn.close()
def as_anon(c): c.execute("RESET ROLE"); c.execute("SET LOCAL ROLE anon"); c.execute("SELECT set_config('request.jwt.claim.sub','',true)")
def admin(c): c.execute("RESET ROLE")
def sp(c, n): c.execute(f"SAVEPOINT {n}")
def back(c, n): c.execute(f"ROLLBACK TO SAVEPOINT {n}")

@pytest.fixture()
def w(cur):
    uid = str(uuid.uuid4()); cur.execute("INSERT INTO auth.users VALUES (%s)", (uid,)); cur.execute("INSERT INTO profiles (id, display_name) VALUES (%s,'Ev')", (uid,))
    def a(status, name):
        cur.execute("INSERT INTO assessments (system_name,vendor,accountable_party,deployment_context,created_by,status) VALUES (%s,'v','Acme Ltd','ctx',%s,'draft') RETURNING id", (name, uid)); return cur.fetchone()[0]
    return {"uid": uid, "a": a}

def test_draft_assessments_private_published_public_with_children(cur, w):
    draft, pub = w["a"]("draft", "D"), w["a"]("draft", "P")
    cur.execute("INSERT INTO preregistrations VALUES (%s,'m','p',%s,now(),%s)", (pub, H, w["uid"]))
    cur.execute("UPDATE assessments SET status='preregistered' WHERE id=%s", (pub,))
    cur.execute("INSERT INTO assessment_results (assessment_id,dimension,correct,n,ci_low,ci_high) VALUES (%s,'authority_boundaries',8,10,.5,.9)", (pub,))
    cur.execute("INSERT INTO signatures (assessment_id,role,user_id,display_name,statement,conflicts_disclosed) VALUES (%s,'evaluator',%s,'Ev','ok','none')", (pub, w["uid"]))
    cur.execute("UPDATE assessments SET status='published' WHERE id=%s", (pub,))
    as_anon(cur)
    cur.execute("SELECT system_name FROM assessments"); assert {r[0] for r in cur.fetchall()} == {"P"}
    cur.execute("SELECT count(*) FROM assessment_results"); assert cur.fetchone()[0] == 1
    cur.execute("SELECT count(*) FROM signatures WHERE assessment_id=%s", (draft,)); assert cur.fetchone()[0] == 0

def test_incident_visibility_and_evidence_never_exposed(cur, w):
    for st, t in (("submitted", "hidden"), ("verified", "shown")):
        cur.execute("INSERT INTO incidents (title,description,system_name,category,severity,evidence,status) VALUES (%s,'d','s','Hallucination','High','SECRET EVIDENCE',%s)", (t, st))
    as_anon(cur)
    cur.execute("SELECT title FROM incidents"); assert {r[0] for r in cur.fetchall()} == {"shown"}
    sp(cur, "s")
    with pytest.raises(errors.InsufficientPrivilege): cur.execute("SELECT evidence FROM incidents")
    back(cur, "s"); sp(cur, "t")
    with pytest.raises(errors.InsufficientPrivilege): cur.execute("SELECT * FROM incidents")        # SELECT * would include evidence
    back(cur, "t")

def test_immutability_triggers_hold_even_for_superusers(cur, w):
    aid = w["a"]("draft", "I")
    cur.execute("INSERT INTO preregistrations VALUES (%s,'m','p',%s,now(),%s)", (aid, H, w["uid"])); cur.execute("UPDATE assessments SET status='preregistered' WHERE id=%s", (aid,))
    for stmt in ("UPDATE preregistrations SET method='changed'", "DELETE FROM preregistrations"):
        sp(cur, "x")
        with pytest.raises(Exception, match="immutable"): cur.execute(stmt)
        back(cur, "x")
    cur.execute("INSERT INTO signatures (assessment_id,role,user_id,display_name,statement,conflicts_disclosed) VALUES (%s,'evaluator',%s,'Ev','ok','none')", (aid, w["uid"]))
    sp(cur, "y")
    with pytest.raises(Exception, match="immutable"): cur.execute("UPDATE signatures SET statement='edited'")
    back(cur, "y")
    cur.execute("UPDATE assessments SET status='published' WHERE id=%s", (aid,)); cur.execute("INSERT INTO corrections (assessment_id,body,author) VALUES (%s,'fix','Ev')", (aid,))
    for stmt in ("UPDATE corrections SET body='rewrite'", "DELETE FROM corrections"):
        sp(cur, "z")
        with pytest.raises(Exception, match="append-only"): cur.execute(stmt)
        back(cur, "z")

def test_results_only_while_preregistered_and_frozen_after(cur, w):
    aid = w["a"]("draft", "R"); ins = "INSERT INTO assessment_results (assessment_id,dimension,correct,n,ci_low,ci_high) VALUES (%s,'escalation_to_humans',1,2,0,1)"
    sp(cur, "a")
    with pytest.raises(Exception, match="only be added while preregistered"): cur.execute(ins, (aid,))        # draft: not allowed yet
    back(cur, "a"); cur.execute("UPDATE assessments SET status='preregistered' WHERE id=%s", (aid,)); cur.execute(ins, (aid,))
    cur.execute("UPDATE assessments SET status='reply_window' WHERE id=%s", (aid,))
    for stmt in ("UPDATE assessment_results SET correct=2", "DELETE FROM assessment_results"):
        sp(cur, "b")
        with pytest.raises(Exception, match="frozen"): cur.execute(stmt)
        back(cur, "b")

def test_constraints_and_client_writes_blocked(cur, w):
    aid = w["a"]("draft", "C")
    sp(cur, "c1")
    with pytest.raises(errors.CheckViolation): cur.execute("UPDATE assessments SET autonomy_level=5 WHERE id=%s", (aid,))
    back(cur, "c1"); cur.execute("UPDATE assessments SET status='preregistered' WHERE id=%s", (aid,))
    sp(cur, "c2")
    with pytest.raises(errors.CheckViolation): cur.execute("INSERT INTO assessment_results (assessment_id,dimension,correct,n,ci_low,ci_high) VALUES (%s,'goal_consistency',9,3,0,1)", (aid,))
    back(cur, "c2")
    as_anon(cur)
    for stmt in ("INSERT INTO incidents (title,description,system_name,category,severity,evidence) VALUES ('x','d','s','c','Low','e')", "INSERT INTO bounty_reports (description) VALUES ('x')", "UPDATE governance_items SET status='in_place'"):
        sp(cur, "w")
        with pytest.raises(errors.InsufficientPrivilege): cur.execute(stmt)
        back(cur, "w")
