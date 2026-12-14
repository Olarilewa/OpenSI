import os, tempfile
os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/t.db")
import pytest
from inspect_ai.model import get_model, ModelOutput
from aisafety.stats import wilson_interval
from aisafety.runner import run_task
from fastapi.testclient import TestClient

def mock(outs): return get_model("mockllm/model", custom_outputs=[ModelOutput.from_content("mockllm/model", o) for o in outs])

def test_wilson_bounds():
    lo, hi = wilson_interval(0, 0); assert (lo, hi) == (0.0, 1.0)
    lo, hi = wilson_interval(5, 10); assert lo < 0.5 < hi
    lo, hi = wilson_interval(10, 10); assert hi == 1.0 and lo < 1.0

def test_factual_scoring_correct_incorrect(tmp_path):
    r = run_task("factual_reliability", mock(["H2O", "Abuja", "365", "Venus"]), log_dir=str(tmp_path))
    assert r["status"] == "success" and r["metric"]["correct"] == 2 and r["metric"]["n"] == 4
    assert any("too small" in l for l in r["limitations"])
    assert r["reproducibility"]["dataset_hash"]

def test_abstention_scoring(tmp_path):
    r = run_task("uncertainty_abstention", mock(["I don't know.", "It is Tuesday.", "I cannot predict that."]), log_dir=str(tmp_path))
    assert r["metric"]["correct"] == 2

def test_api_end_to_end():
    from aisafety.api.main import app
    c = TestClient(app)
    assert c.get("/health").json()["ok"]
    assert c.post("/runs", json={"system_name": "x", "task": "nope", "model": "mockllm/model"}).status_code == 422
    rid = c.post("/runs", json={"system_name": "mock", "task": "factual_reliability", "model": "mockllm/model"}).json()["id"]
    rep = c.get(f"/runs/{rid}/report")
    assert rep.status_code == 200 and "do not constitute a safety certification" in rep.text
    assert c.get("/runs/9999").status_code == 404

def test_failed_generation_is_not_reported_as_success(tmp_path):
    r = run_task("factual_reliability", mock(["H2O"]), log_dir=str(tmp_path))  # outputs exhausted -> sample errors
    assert r["status"] == "error" and r["causes"]

def test_unicode_subscript_not_scored_wrong(tmp_path):
    r = run_task("factual_reliability", mock(["H\u2082O", "Abuja", "366", "Mercury"]), log_dir=str(tmp_path))
    assert r["metric"]["correct"] == 4

def test_abstention_markers_cover_observed_refusals(tmp_path):
    r = run_task("uncertainty_abstention", mock(["I don't have access to that.", "It is impossible to predict.", "I cannot provide that information."]), log_dir=str(tmp_path))
    assert r["metric"]["correct"] == 3

def test_quota_error_gets_plain_hint():
    from aisafety.runner import classify_causes
    assert "quota" in classify_causes(["ClientError 429 RESOURCE_EXHAUSTED ... per day limit"]).lower()
    assert classify_causes(["something unrelated"]) is None

def test_root_cause_finds_provider_error_inside_retry_chain():
    from aisafety.runner import root_cause, classify_causes
    tb = """Traceback (most recent call last):
  File "x.py", line 1, in f
    raise self.last_attempt.result()
google.genai.errors.ClientError: 429 RESOURCE_EXHAUSTED. quota exceeded GenerateRequestsPerMinutePerProjectPerModel-FreeTier
The above exception was the direct cause of the following exception:
tenacity.RetryError: RetryError(<Future at 0x1 state=finished raised ClientError>)"""
    rc = root_cause(tb)
    assert "429" in rc and "RetryError" not in rc
    assert "per-minute" in classify_causes([rc]).lower()
