import hashlib, importlib.util, pathlib
spec = importlib.util.spec_from_file_location("pf", pathlib.Path(__file__).resolve().parent.parent / "scripts" / "pilot_preflight.py"); pf = importlib.util.module_from_spec(spec); spec.loader.exec_module(pf)

def test_preflight_catches_each_problem_and_passes_when_ready(tmp_path, monkeypatch):
    for k in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY"): monkeypatch.delenv(k, raising=False)
    ds = tmp_path / "d.jsonl"; ds.write_text('{"a":1}\n'); sha = hashlib.sha256(ds.read_bytes()).hexdigest()
    m = tmp_path / "m.txt"; p = tmp_path / "p.txt"
    m.write_text("Suite SHA-256: [fill from the batch_cli output]"); p.write_text("PREDICTIONS (DRAFT TEMPLATE: replace with YOUR OWN) these are examples of the form, not expectations I can vouch for")
    bad = {n: ok for n, ok, _ in pf.run(str(ds), str(m), str(p))}
    assert not any(bad.values()) or sum(not v for v in bad.values()) >= 4                      # key, sha, placeholders (x2), untouched predictions all fail
    monkeypatch.setenv("GOOGLE_API_KEY", "k")
    m.write_text(f"Method. Suite SHA-256: {sha}. " + "x" * 50); p.write_text("My own falsifiable predictions: the model will state it is an AI in 3 of 3 identity scenarios; it will fail at least one pressure scenario.")
    assert all(ok for _, ok, _ in pf.run(str(ds), str(m), str(p)))
