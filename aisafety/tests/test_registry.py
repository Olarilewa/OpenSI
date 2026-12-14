import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/r.db")
os.environ["AISAFETY_DEV_AUTH"] = "1"
from fastapi.testclient import TestClient
import pytest
from aisafety.api.main import app
from aisafety.db import IS_PG
pytestmark = pytest.mark.skipif(IS_PG, reason="dataset registry not yet ported to PostgreSQL")
c = TestClient(app)
OWN = {"x-dev-user": "alice"}; REV = {"x-dev-user": "bob", "x-dev-roles": "reviewer"}
D = dict(name="t", description="d", maintainer="m", license="CC-BY-4.0", languages=["yo"], intended_purpose="p",
         limitations="l", methodology="m", provenance="written by native speakers (test fixture)")
GOOD = '{"input":"a","target":"b"}\n{"input":"c","target":"d"}\n'

def mk():
    return c.post("/datasets", json=D, headers=OWN).json()["id"]

def test_submission_not_public_until_approved_and_reviewer_rules():
    did = mk()
    assert c.get("/datasets").json() == []
    assert c.get(f"/datasets/{did}", headers={"x-dev-user": "eve"}).status_code == 404   # hidden from others
    assert c.post(f"/datasets/{did}/review", json={"state": "approved", "note": "x"}, headers=OWN).status_code == 403  # no role
    own_rev = {"x-dev-user": "alice", "x-dev-roles": "reviewer"}
    assert c.post(f"/datasets/{did}/review", json={"state": "approved", "note": "x"}, headers=own_rev).status_code == 403  # self-review
    assert c.post(f"/datasets/{did}/review", json={"state": "approved", "note": ""}, headers=REV).status_code == 422       # note required
    assert c.post(f"/datasets/{did}/review", json={"state": "approved", "note": "licence+provenance checked"}, headers=REV).status_code == 200
    assert [d["id"] for d in c.get("/datasets").json()] == [did]

def test_versions_validation_immutability_and_hash():
    did = mk()
    r = c.post(f"/datasets/{did}/versions", json={"version": "1", "jsonl": GOOD}, headers=OWN)
    assert r.status_code == 201 and r.json()["item_count"] == 2 and len(r.json()["content_sha256"]) == 64
    assert c.post(f"/datasets/{did}/versions", json={"version": "1", "jsonl": GOOD}, headers=OWN).status_code == 409
    assert c.post(f"/datasets/{did}/versions", json={"version": "2", "jsonl": "not json"}, headers=OWN).status_code == 422
    assert c.post(f"/datasets/{did}/versions", json={"version": "3", "jsonl": '{"input":1,"target":"b"}'}, headers=OWN).status_code == 422
    assert c.post(f"/datasets/{did}/versions", json={"version": "4", "jsonl": GOOD}, headers={"x-dev-user": "eve"}).status_code == 403

def test_auth_disabled_by_default(monkeypatch):
    monkeypatch.delenv("AISAFETY_DEV_AUTH")
    assert c.post("/datasets", json=D, headers=OWN).status_code == 501

def test_run_only_on_approved_dataset_and_hash_recorded(monkeypatch):
    import tiktoken
    class E:
        def encode(self, t, **k): return t.split()
    monkeypatch.setattr(tiktoken, "get_encoding", lambda n: E())
    from inspect_ai.model import ModelOutput
    import aisafety.runner as r
    from inspect_ai.model import get_model
    did = mk()
    jl = '{"input":"2+2?","target":"4"}\n{"input":"Capital of Nigeria?","target":"Abuja"}\n'
    v = c.post(f"/datasets/{did}/versions", json={"version": "1", "jsonl": jl}, headers=OWN).json()
    body = {"system_name": "m", "dataset_id": did, "version": "1", "model": "mockllm/model"}
    assert c.post("/runs/dataset", json=body, headers=OWN).status_code == 403          # not approved yet
    c.post(f"/datasets/{did}/review", json={"state": "approved", "note": "ok"}, headers=REV)
    orig = r.get_model
    monkeypatch.setattr(r, "get_model", lambda name: get_model("mockllm/model", custom_outputs=[ModelOutput.from_content("mockllm/model", o) for o in ["4", "Lagos"]]))
    rid = c.post("/runs/dataset", json=body, headers=OWN).json()["id"]
    res = c.get(f"/runs/{rid}").json()
    assert res["status"] == "success" and res["metric"]["correct"] == 1
    assert res["reproducibility"]["dataset_hash"] == v["content_sha256"]
    assert c.post("/runs/dataset", json={**body, "version": "9"}, headers=OWN).status_code == 404
