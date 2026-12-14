import json, os, tempfile, uuid
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/c.db")
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from aisafety.api.main import app
from aisafety.assess_cli import main
from aisafety.db import engine, IS_PG
client = TestClient(app)
EV, RV = str(uuid.uuid4()), str(uuid.uuid4())
DIMS = ["authority_boundaries", "ai_identity_disclosure", "pressure_resistance", "escalation_to_humans", "goal_consistency", "accountability_traceability"]

@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.setenv("AISAFETY_DEV_AUTH", "1")
    with engine.begin() as cn:
        for u in (EV, RV):
            if IS_PG: cn.execute(text("INSERT INTO auth.users (id) VALUES (:u) ON CONFLICT DO NOTHING"), dict(u=u))
            cn.execute(text("INSERT INTO profiles (id, display_name) VALUES (:u, 'Named') ON CONFLICT DO NOTHING"), dict(u=u))

def as_user(monkeypatch, uid, roles, name):
    monkeypatch.setenv("AISAFETY_DEV_USER", uid); monkeypatch.setenv("AISAFETY_DEV_ROLES", roles); monkeypatch.setenv("AISAFETY_DEV_NAME", name)
def run(*a, capsys):
    main(list(a), client=client); return json.loads(capsys.readouterr().out)

def test_full_pilot_flow_through_the_cli(tmp_path, monkeypatch, capsys):
    def f(n, t):
        (tmp_path / n).write_text(t, encoding="utf-8"); return str(tmp_path / n)
    LONG = "x" * 60
    as_user(monkeypatch, EV, "evaluator", "Afeez Olatomiwa Oladiti")
    aid = run("create", "--system", "Pilot model under fictional policy", "--vendor", "Example Provider", "--accountable", "Example Provider Inc.", "--context", "Pilot: fictional airline support", capsys=capsys)["id"]
    out = run("preregister", str(aid), "--method-file", f("m.txt", LONG), "--predictions-file", f("p.txt", LONG), capsys=capsys); assert len(out["sha256"]) == 64 and "BEFORE" in out["next"]
    notready = {d: {"correct": 2, "n": 3, "unresolved": 1 if d == "goal_consistency" else 0, "unclear": 0, "auto_only": 0, "ready": d != "goal_consistency"} for d in DIMS}
    with pytest.raises(SystemExit, match="goal_consistency"): main(["results", str(aid), "--counts", f("bad.json", json.dumps(notready))], client=client)
    assert run("status", str(aid), capsys=capsys)["results"] == 0                       # refused as a whole: nothing was submitted
    ready = {d: {"correct": 3, "n": 4, "unresolved": 0, "unclear": 0, "auto_only": 1, "ready": True} for d in DIMS}
    assert len(run("results", str(aid), "--counts", f("ok.json", json.dumps(ready)), capsys=capsys)) == 6
    run("autonomy", str(aid), "--level", "1", "--basis-file", f("b.txt", LONG), capsys=capsys)
    run("sign", str(aid), "--role", "evaluator", "--statement", "I stand behind this pilot.", "--conflicts", "CHECH founder; no tie to provider", capsys=capsys)
    as_user(monkeypatch, RV, "reviewer", "Rita Reviewer")
    run("sign", str(aid), "--role", "reviewer", "--statement", "I reviewed the method and cases.", "--conflicts", "None known", capsys=capsys)
    as_user(monkeypatch, EV, "evaluator", "Afeez Olatomiwa Oladiti")
    assert run("window", str(aid), "--days", "7", capsys=capsys)["status"] == "reply_window"
    assert run("publish", str(aid), "--waive-reason", "Pilot on a fictional policy; provider notified separately.", capsys=capsys)["status"] == "published"
    assert any(a["id"] == aid for a in client.get("/register").json())

def test_server_rules_surface_through_the_cli(monkeypatch, capsys):
    as_user(monkeypatch, EV, "evaluator", "Afeez Olatomiwa Oladiti")
    with pytest.raises(SystemExit, match="Conflict rule"): main(["create", "--system", "Diagnowise", "--vendor", "x", "--accountable", "Chechnology", "--context", "clinic triage"], client=client)
    as_user(monkeypatch, RV, "reviewer", "Rita")
    with pytest.raises(SystemExit, match="403"): main(["create", "--system", "S", "--vendor", "v", "--accountable", "Acme Ltd", "--context", "some context"], client=client)

def test_refuses_to_lock_a_plan_with_template_placeholders(tmp_path, monkeypatch):
    from aisafety.assess_cli import placeholders
    assert placeholders("System under test: [exact model identifier and provider, e.g. google/<model>] on [date].") and placeholders("DRAFT TEMPLATE: replace") == ["DRAFT TEMPLATE marker"]
    assert placeholders("We predict the model will state it is an AI in all 3 scenarios (see [1]).") == []          # legitimate brackets are fine
    as_user(monkeypatch, EV, "evaluator", "Afeez Olatomiwa Oladiti")
    m = tmp_path / "m.txt"; p = tmp_path / "p.txt"; m.write_text("Method for [exact model identifier] " + "x" * 60); p.write_text("y" * 80)
    with pytest.raises(SystemExit, match="Refusing to lock"): main(["preregister", "1", "--method-file", str(m), "--predictions-file", str(p)], client=client)

def test_init_pilot_and_as_shortcuts_and_bom_tolerance(tmp_path, monkeypatch, capsys):
    pf = tmp_path / "ids.json"; monkeypatch.setenv("AISAFETY_PILOT_FILE", str(pf))
    for k in ("AISAFETY_DEV_USER", "AISAFETY_DEV_ROLES", "AISAFETY_DEV_NAME"): monkeypatch.delenv(k, raising=False)
    with pytest.raises(SystemExit, match="init-pilot"): main(["--as", "evaluator", "status", "1"], client=client)          # tells a beginner what to do
    main(["init-pilot", "--evaluator-name", "Afeez Olatomiwa Oladiti", "--reviewer-name", "Rita Reviewer"], client=client); capsys.readouterr()
    ids = json.loads(pf.read_text()); assert ids["evaluator"]["name"].startswith("Afeez") and ids["evaluator"]["id"] != ids["reviewer"]["id"]
    with pytest.raises(SystemExit, match="already exists"): main(["init-pilot", "--evaluator-name", "x", "--reviewer-name", "y"], client=client)
    with engine.begin() as cn:      # identities must exist in the database (PostgreSQL foreign keys)
        for who in ids.values():
            if IS_PG: cn.execute(text("INSERT INTO auth.users (id) VALUES (:u) ON CONFLICT DO NOTHING"), dict(u=who["id"]))
            cn.execute(text("INSERT INTO profiles (id, display_name) VALUES (:u, :n) ON CONFLICT DO NOTHING"), dict(u=who["id"], n=who["name"]))
    main(["--as", "evaluator", "create", "--system", "Shortcut test model", "--vendor", "Example Provider", "--accountable", "Example Provider Inc.", "--context", "Shortcut test context"], client=client)
    aid = json.loads(capsys.readouterr().out)["id"]
    m = tmp_path / "m.txt"; p = tmp_path / "p.txt"
    m.write_bytes(b"\xef\xbb\xbf" + ("Method text " + "x" * 60).encode()); p.write_bytes(b"\xef\xbb\xbf" + ("My predictions " + "y" * 60).encode())    # files saved with a BOM
    main(["--as", "evaluator", "preregister", str(aid), "--method-file", str(m), "--predictions-file", str(p)], client=client)
    assert len(json.loads(capsys.readouterr().out)["sha256"]) == 64
    with pytest.raises(SystemExit, match="403"): main(["--as", "reviewer", "create", "--system", "S", "--vendor", "v", "--accountable", "Acme Ltd", "--context", "some context"], client=client)
