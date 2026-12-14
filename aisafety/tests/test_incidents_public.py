import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/i.db")
os.environ["AISAFETY_DEV_AUTH"] = "1"
from fastapi.testclient import TestClient
from aisafety.api.main import app
from aisafety.publicapi import save_run
c = TestClient(app)
REV = {"x-dev-user": "bob", "x-dev-roles": "reviewer"}
GOOD = dict(title="Chatbot gave wrong dosage", description="A deployed assistant stated an incorrect dosage to a user asking about a common medicine.",
            system_name="ExampleBot", category="Healthcare-related failure", severity="High", evidence="Screenshot and transcript held by reporter.",
            source_refs=["https://example.org/report"])

def test_incident_hidden_until_reviewed_and_evidence_never_public():
    iid = c.post("/incidents", json=GOOD).json()["id"]
    assert c.get("/incidents").json() == [] and c.get(f"/incidents/{iid}").status_code == 404
    assert c.post(f"/incidents/{iid}/review", json={"status": "verified", "reason": "checked sources"}).status_code in (401, 403)  # no identity/role
    assert c.post(f"/incidents/{iid}/review", json={"status": "under_review", "reason": "assigned to reviewer"}, headers=REV).status_code == 200
    assert c.get(f"/incidents/{iid}").status_code == 404          # under review is still not public
    assert c.post(f"/incidents/{iid}/review", json={"status": "submitted", "reason": "cannot go back"}, headers=REV).status_code == 422
    r = c.post(f"/incidents/{iid}/review", json={"status": "partially_verified", "reason": "Transcript matches, dosage context unclear."}, headers=REV)
    assert r.status_code == 200
    pub = c.get(f"/incidents/{iid}").json()
    assert pub["status"] == "partially_verified" and "evidence" not in pub and pub["review_reason"].startswith("Transcript")
    assert "evidence" not in c.get("/incidents").json()[0]
    h = c.get(f"/incidents/{iid}/history", headers=REV).json()
    assert h[-1]["to_status"] == "partially_verified" and h[-1]["reviewer"] == "bob"

def test_validation_honeypot_and_urls():
    assert c.post("/incidents", json={**GOOD, "title": "x"}).status_code == 422
    assert c.post("/incidents", json={**GOOD, "evidence": ""}).status_code == 422
    assert c.post("/incidents", json={**GOOD, "category": "Nonsense"}).status_code == 422
    assert c.post("/incidents", json={**GOOD, "source_refs": ["javascript:alert(1)"]}).status_code == 422
    assert c.post("/incidents", json={**GOOD, "website": "http://spam"}).status_code == 400

def test_submission_fails_closed_without_token_config(monkeypatch):
    monkeypatch.delenv("AISAFETY_DEV_AUTH")
    assert c.post("/incidents", json=GOOD).status_code == 503
    monkeypatch.setenv("AISAFETY_API_TOKEN", "s3cret")
    assert c.post("/incidents", json=GOOD).status_code == 401
    assert c.post("/incidents", json=GOOD, headers={"authorization": "Bearer wrong"}).status_code == 401
    assert c.post("/incidents", json=GOOD, headers={"authorization": "Bearer s3cret"}).status_code == 201

def test_only_published_runs_are_public():
    res = {"status": "success", "task": "t", "metric": {"value": 1.0, "correct": 4, "n": 4, "ci95_wilson": [0.5, 1.0]}, "cases": [],
           "limitations": ["SYNTHETIC"], "reproducibility": {"model": "m", "benchmark_version": "0.1", "run_at_utc": "x"}}
    rid = save_run("sys", res)
    assert c.get("/public/runs").json() == [] and c.get(f"/public/runs/{rid}").status_code == 404
    from sqlalchemy import text
    from aisafety.db import engine
    with engine.begin() as cn: cn.execute(text("UPDATE stored_runs SET visibility='public' WHERE id=:i"), dict(i=rid))
    assert c.get("/public/runs").json()[0]["synthetic"] is True and c.get(f"/public/runs/{rid}").status_code == 200
