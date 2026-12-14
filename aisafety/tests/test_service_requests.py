import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/s.db")
import pytest
from fastapi.testclient import TestClient
from aisafety.api.main import app
c = TestClient(app)
SVC = {"authorization": "Bearer svc"}
TEAM = {"x-dev-user": "team-1", "x-dev-roles": "evaluator", "x-dev-name": "Team"}
GOOD = dict(name="Ada Obi", email="ada@example.org", organization="Example Startup", requester_type="Small startup",
            system_description="A customer support chatbot built on a hosted model that handles refund questions.",
            use_case="Customers ask about refunds; it must not promise outcomes it cannot approve.",
            evaluation_types=["Authority & accountability (AI Principal)", "Over-reliance & human-AI interaction"], authorized=True, consent=True)

@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("AISAFETY_API_TOKEN", "svc"); monkeypatch.setenv("AISAFETY_DEV_AUTH", "1")

def test_submission_requires_the_service_token_and_fails_closed(monkeypatch):
    assert c.post("/service-requests", json=GOOD).status_code == 401
    monkeypatch.delenv("AISAFETY_API_TOKEN"); monkeypatch.delenv("AISAFETY_DEV_AUTH")
    assert c.post("/service-requests", json=GOOD, headers=SVC).status_code == 503
    monkeypatch.setenv("AISAFETY_DEV_AUTH", "1"); monkeypatch.setenv("AISAFETY_API_TOKEN", "svc")
    r = c.post("/service-requests", json=GOOD, headers=SVC); assert r.status_code == 201 and r.json()["status"] == "new"

def test_validation_honeypot_authorization_consent_and_conflict_rule():
    bad = lambda **kw: c.post("/service-requests", json={**GOOD, **kw}, headers=SVC).status_code
    assert bad(email="not-an-email") == 422 and bad(evaluation_types=[]) == 422 and bad(evaluation_types=["Magic"]) == 422
    assert bad(requester_type="Pirate") == 422 and bad(system_description="too short") == 422
    assert bad(authorized=False) == 422 and bad(consent=False) == 422
    assert bad(website="http://spam") == 400
    assert bad(organization="Chechnology") == 422 and bad(system_description="Our product Diagnowise helps clinicians triage patients safely.") == 422

def test_requests_hold_personal_data_and_only_the_team_can_see_them():
    rid = c.post("/service-requests", json=GOOD, headers=SVC).json()["id"]
    assert c.get("/service-requests").status_code == 401                                             # no identity
    assert c.get("/service-requests", headers={"x-dev-user": "r", "x-dev-roles": "reviewer"}).status_code == 403   # wrong role
    rows = c.get("/service-requests", headers=TEAM).json()
    mine = next(r for r in rows if r["id"] == rid)
    assert mine["email"] == "ada@example.org" and mine["evaluation_types"][0].startswith("Authority") and mine["status"] == "new"
    assert c.get("/service-requests?status=accepted", headers=TEAM).json() == []

def test_triage_status_needs_a_note_and_is_audited():
    rid = c.post("/service-requests", json=GOOD, headers=SVC).json()["id"]
    assert c.post(f"/service-requests/{rid}/status", json={"status": "contacted", "note": "ok"}, headers=TEAM).status_code == 422   # note too short
    assert c.post(f"/service-requests/{rid}/status", json={"status": "vibes", "note": "long enough note"}, headers=TEAM).status_code == 422
    assert c.post(f"/service-requests/{rid}/status", json={"status": "contacted", "note": "Emailed on first contact"}, headers=TEAM).status_code == 200
    assert c.post("/service-requests/99999/status", json={"status": "declined", "note": "no such request here"}, headers=TEAM).status_code == 404
    assert next(r for r in c.get("/service-requests", headers=TEAM).json() if r["id"] == rid)["internal_note"] == "Emailed on first contact"
