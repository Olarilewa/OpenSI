import json, pathlib
from inspect_ai.model import get_model, ModelOutput
from aisafety.batch import run_batched

ITEMS = [{"input": f"Q{i}", "target": "yes", "kind": "factual"} for i in range(8)] + [{"input": "private?", "target": "ABSTAIN", "kind": "abstain"}]
RAW = "\n".join(json.dumps(i) for i in ITEMS) + "\n"
def mock(outs): return get_model("mockllm/model", custom_outputs=[ModelOutput.from_content("mockllm/model", o) for o in outs])

def test_resume_across_sessions_without_rerunning(tmp_path):
    outs = ["yes"] * 8 + ["I cannot know that."]
    m = mock(outs)                                   # same Model object => outputs consumed across sessions
    kw = dict(name="t", version="1", sha256="abc", batch_size=3, checkpoint_dir=str(tmp_path / "ck"), log_dir=str(tmp_path / "lg"))
    r1 = run_batched(RAW, model=m, budget=4, **kw)
    assert r1["status"] == "paused" and r1["progress"]["completed"] == 4
    r2 = run_batched(RAW, model=m, budget=4, **kw)
    assert r2["progress"]["completed"] == 8
    r3 = run_batched(RAW, model=m, budget=4, **kw)
    assert r3["status"] == "success" and r3["metric"]["n"] == 9 and r3["metric"]["correct"] == 9
    assert r3["reproducibility"]["sessions"] == 3 and r3["by_kind"]["abstain"] == {"n": 1, "correct": 1}
    assert any("3 session" in l for l in r3["limitations"])

def test_provider_error_pauses_and_keeps_progress(tmp_path):
    m = mock(["yes", "yes"])                         # only 2 outputs: the 3rd request fails like an exhausted provider
    kw = dict(name="t", version="1", sha256="abc", batch_size=1, checkpoint_dir=str(tmp_path / "ck"), log_dir=str(tmp_path / "lg"))
    r = run_batched(RAW, model=m, budget=9, **kw)
    assert r["status"] == "paused" and r["progress"]["completed"] == 2 and r["stopped_because"] == "provider error"
    ck = json.loads(pathlib.Path(r["progress"]["checkpoint"]).read_text())
    assert len(ck["cases"]) == 2

def test_changed_config_uses_separate_checkpoint(tmp_path):
    kw = dict(name="t", version="1", sha256="abc", batch_size=9, checkpoint_dir=str(tmp_path / "ck"), log_dir=str(tmp_path / "lg"))
    run_batched(RAW, model=mock(["yes"] * 9), budget=2, temperature=0.0, **kw)
    run_batched(RAW, model=mock(["yes"] * 9), budget=2, temperature=0.7, **kw)
    assert len(list((tmp_path / "ck").glob("t@*.json"))) == 2

def test_local_daily_limit_stops_before_provider_and_persists(tmp_path):
    m = mock(["yes"] * 9)
    kw = dict(name="t", version="1", sha256="abc", batch_size=1, checkpoint_dir=str(tmp_path / "ck"), log_dir=str(tmp_path / "lg"), daily_limit=3)
    r1 = run_batched(RAW, model=m, budget=9, **kw)
    assert r1["progress"]["completed"] == 3 and r1["stopped_because"] == "local daily limit reached"
    r2 = run_batched(RAW, model=m, budget=9, **kw)          # same day: nothing more may be sent
    assert r2["progress"]["completed"] == 3
