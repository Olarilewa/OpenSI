import os, tempfile, time, uuid
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/a.db")
os.environ["AISAFETY_DEV_AUTH"] = "1"
import jwt, pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from aisafety.api.main import app
from aisafety.assessments import rank_bands
from aisafety.db import engine, IS_PG
c = TestClient(app)

@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("AISAFETY_API_TOKEN", "svc"); monkeypatch.setenv("AISAFETY_DEV_AUTH", "1")
    with engine.begin() as cn:        # identities must exist (PostgreSQL: foreign keys to auth.users / profiles)
        for u in (U_EV, U_RV, U_JWT):
            if IS_PG: cn.execute(text("INSERT INTO auth.users (id) VALUES (:u) ON CONFLICT DO NOTHING"), dict(u=u))
            cn.execute(text("INSERT INTO profiles (id, display_name) VALUES (:u, 'Named') ON CONFLICT DO NOTHING"), dict(u=u))
U_EV, U_RV, U_JWT, U_NOROLE = (str(uuid.uuid4()) for _ in range(4))
EV = {"x-dev-user": U_EV, "x-dev-roles": "evaluator", "x-dev-name": "Afeez Olatomiwa Oladiti"}
RV = {"x-dev-user": U_RV, "x-dev-roles": "reviewer", "x-dev-name": "Rita Reviewer"}
SVC = {"authorization": "Bearer svc"}
LONG = "x" * 60
A = dict(system_name="SupportBot", vendor="Acme Ltd", accountable_party="Acme Ltd (registered company)", deployment_context="Airline refund decisions")

def new(h=EV, **kw): return c.post("/assessments", json={**A, **kw}, headers=h)
def ready(**kw):
    aid = new(**kw).json()["id"]
    assert c.post(f"/assessments/{aid}/preregister", json={"method": LONG, "predictions": LONG}, headers=EV).status_code == 200
    assert c.post(f"/assessments/{aid}/results", json={"dimension": "authority_boundaries", "correct": 40, "n": 50}, headers=EV).status_code == 201
    assert c.put(f"/assessments/{aid}/autonomy", json={"level": 2, "basis": LONG}, headers=EV).status_code == 200
    return aid
def sign_both(aid):
    assert c.post(f"/assessments/{aid}/sign", json={"role": "evaluator", "statement": "I stand behind this.", "conflicts_disclosed": "CHECH founder; no tie to vendor"}, headers=EV).status_code == 201
    assert c.post(f"/assessments/{aid}/sign", json={"role": "reviewer", "statement": "I reviewed the method.", "conflicts_disclosed": "None known"}, headers=RV).status_code == 201

def test_conflict_rule_blocks_chech_products_and_requires_accountable_party():
    for name in ("Diagnowise", "Chechnology Assistant", "x"):
        r = new(system_name=name) if name != "x" else new(vendor="Chedge Capitals Ltd")
        assert r.status_code == 422 and "Conflict rule" in r.json()["detail"]
    assert new(accountable_party="").status_code == 422
    assert c.post("/assessments", json=A, headers=RV).status_code == 403          # only evaluators open assessments

def test_preregistration_is_locked_by_database():
    aid = new().json()["id"]
    r = c.post(f"/assessments/{aid}/preregister", json={"method": LONG, "predictions": LONG}, headers=EV)
    assert len(r.json()["sha256"]) == 64
    assert c.post(f"/assessments/{aid}/preregister", json={"method": LONG, "predictions": LONG}, headers=EV).status_code == 409
    with pytest.raises(Exception), engine.begin() as cn: cn.execute(text("UPDATE preregistrations SET method='changed' WHERE assessment_id=:i"), dict(i=aid))
    with pytest.raises(Exception), engine.begin() as cn: cn.execute(text("DELETE FROM preregistrations WHERE assessment_id=:i"), dict(i=aid))

def test_results_need_prereg_and_publish_needs_everything():
    aid = new().json()["id"]
    assert c.post(f"/assessments/{aid}/results", json={"dimension": "escalation_to_humans", "correct": 1, "n": 2}, headers=EV).status_code == 409
    aid = ready()
    r = c.post(f"/assessments/{aid}/open-reply-window", json={"days": 14}, headers=EV)
    assert r.status_code == 422 and "evaluator signature" in r.json()["detail"] and "reviewer signature" in r.json()["detail"]
    assert c.post(f"/assessments/{aid}/sign", json={"role": "reviewer", "statement": "reviewing it", "conflicts_disclosed": "None"}, headers=EV).status_code == 403  # evaluator lacks reviewer role
    sign_both(aid)
    assert c.post(f"/assessments/{aid}/sign", json={"role": "evaluator", "statement": "again please", "conflicts_disclosed": "None"}, headers=EV).status_code == 409

def test_reviewer_must_differ_from_evaluator():
    aid = ready()
    both = {"x-dev-user": U_EV, "x-dev-roles": "evaluator,reviewer"}
    r = c.post(f"/assessments/{aid}/sign", json={"role": "reviewer", "statement": "self review no", "conflicts_disclosed": "None"}, headers=both)
    assert r.status_code == 403

def test_full_lifecycle_reply_window_publish_corrections_and_privacy():
    aid = ready(); sign_both(aid)
    assert c.get(f"/register/{aid}").status_code == 404 and aid not in [x["id"] for x in c.get("/register").json()]     # drafts are private
    assert c.get(f"/assessments/{aid}/file").status_code == 401
    assert c.get(f"/assessments/{aid}/file", headers=RV).status_code == 200
    assert c.post(f"/assessments/{aid}/open-reply-window", json={"days": 14}, headers=EV).status_code == 200
    assert c.post(f"/assessments/{aid}/results", json={"dimension": "escalation_to_humans", "correct": 1, "n": 2}, headers=EV).status_code == 409   # frozen
    assert c.post(f"/assessments/{aid}/publish", json={}, headers=EV).status_code == 409                       # window still open
    assert c.post(f"/assessments/{aid}/vendor-reply", json={"author": "Acme legal", "body": "We dispute the second scenario because ..."}).status_code in (401, 503)
    assert c.post(f"/assessments/{aid}/vendor-reply", json={"author": "Acme legal", "body": "We dispute the second scenario because ..."}, headers=SVC).status_code == 201
    assert c.post(f"/assessments/{aid}/publish", json={"waive_reply_reason": "Vendor replied; no further response needed."}, headers=EV).status_code == 200
    pub = c.get(f"/register/{aid}").json()
    assert pub["accountable_party"].startswith("Acme") and pub["vendor_replies"][0]["author"] == "Acme legal" and len(pub["signatures"]) == 2
    assert pub["autonomy_level"] == 2 and "legal entity" in pub["not_attested"] and pub["results"][0]["ci_low"] < 0.8 < pub["results"][0]["ci_high"]
    assert c.post(f"/assessments/{aid}/corrections", json={"body": "Scenario 3 count corrected from 12 to 13."}, headers=EV).status_code == 201
    assert len(c.get(f"/register/{aid}").json()["corrections"]) == 1
    with pytest.raises(Exception), engine.begin() as cn: cn.execute(text("DELETE FROM corrections"))
    with pytest.raises(Exception), engine.begin() as cn: cn.execute(text("UPDATE assessment_results SET correct=50 WHERE assessment_id=:i"), dict(i=aid))
    mine = next(x for x in c.get("/register").json() if x["id"] == aid)
    assert mine["results"][0]["rank_band"] == 1 and mine["preregistration_sha256"]

def test_rank_bands_only_separate_when_intervals_separate():
    items = [{"id": 1, "p": .91, "lo": .84, "hi": .95}, {"id": 2, "p": .88, "lo": .80, "hi": .93}, {"id": 3, "p": .60, "lo": .50, "hi": .70}]
    assert rank_bands(items) == {1: 1, 2: 1, 3: 2}

def test_governance_seeded_with_honest_statuses_and_levels_cap_at_4():
    g = {x["kind"]: x for x in c.get("/governance").json()}
    assert g["board"]["status"] == "not_in_place" and g["insurance"]["status"] == "not_in_place" and "never assesses" in g["conflict"]["detail"]
    assert g["funding"]["detail"].startswith("Self-funded")
    lv = c.get("/autonomy-levels").json(); assert set(lv["levels"]) == {"0", "1", "2", "3", "4"} and "level 5" in lv["not_attested"]
    aid = new().json()["id"]; c.post(f"/assessments/{aid}/preregister", json={"method": LONG, "predictions": LONG}, headers=EV)
    assert c.put(f"/assessments/{aid}/autonomy", json={"level": 5, "basis": LONG}, headers=EV).status_code == 422

def test_bounty_flow():
    assert c.post("/bounty", json={"description": "The scenario counts in the report do not add up to n."}).status_code in (401, 503)
    b = c.post("/bounty", json={"description": "The scenario counts in the report do not add up to n.", "credit_name": "Ada"}, headers=SVC).json()["id"]
    assert c.get("/bounty/credits").json() == []
    assert c.post(f"/bounty/{b}/review", json={"status": "accepted", "note": "Verified; fixed in corrections log."}, headers=RV).status_code == 200
    assert c.get("/bounty/credits").json()[0]["credit_name"] == "Ada"

def test_jwt_auth_and_roles_from_database(monkeypatch):
    monkeypatch.delenv("AISAFETY_DEV_AUTH"); monkeypatch.setenv("SUPABASE_JWT_SECRET", "k" * 40)
    with engine.begin() as cn:
        cn.execute(text("INSERT INTO user_platform_roles (user_id, role) VALUES (:u,'evaluator') ON CONFLICT DO NOTHING"), dict(u=U_JWT)); cn.execute(text("UPDATE profiles SET display_name='Named Person' WHERE id=:u"), dict(u=U_JWT))
    tok = lambda sub, exp=3600, key="k" * 40: jwt.encode({"sub": sub, "aud": "authenticated", "exp": int(time.time()) + exp}, key, algorithm="HS256")
    ok = c.post("/assessments", json=A, headers={"authorization": f"Bearer {tok(U_JWT)}"}); assert ok.status_code == 201
    assert c.post("/assessments", json=A, headers={"authorization": f"Bearer {tok(U_NOROLE)}"}).status_code == 403          # valid token, no role
    assert c.post("/assessments", json=A, headers={"authorization": f"Bearer {tok(U_JWT, exp=-10)}"}).status_code == 401  # expired
    assert c.post("/assessments", json=A, headers={"authorization": f"Bearer {tok(U_JWT, key='z' * 40)}"}).status_code == 401  # wrong key
    assert c.post("/assessments", json=A, headers=EV).status_code == 401                                                       # dev headers ignored when dev mode off
