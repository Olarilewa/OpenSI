import json, pathlib
import pytest
from inspect_ai.model import get_model, ModelOutput
from aisafety.batch import run_batched
from aisafety.benchmarks.multilingual import judge_numeric, to_number, numbers

DS = pathlib.Path("datasets/mgsm_global_n10.jsonl"); FULL = pathlib.Path("datasets/mgsm_global_full.jsonl")
def mock(outs): return get_model("mockllm/model", custom_outputs=[ModelOutput.from_content("mockllm/model", o) for o in outs])

@pytest.mark.parametrize("text,expected", [("1,800", 1800), ("1.800", 1800), ("1 800", 1800), ("1\u202f800", 1800), ("1\u00a0800", 1800), ("3,5", 3.5), ("3.5", 3.5), ("1.234,56", 1234.56), ("1,234.56", 1234.56), ("-7", -7), ("18", 18)])
def test_number_formats_across_languages(text, expected): assert to_number(text) == pytest.approx(expected)

def test_scorer_rules():
    assert judge_numeric("Paso 1: 16-3-4 = 9. 9 x 2 = 18. Respuesta: $18", "18") == "C"
    assert judge_numeric("Il gagne 80 000 euros au total.", "80000") == "C"
    assert judge_numeric("Das ergibt 80.000 Euro.", "80000") == "C"
    assert judge_numeric("The answer is 17.", "18") == "I"
    assert judge_numeric("", "18") == "I" and judge_numeric("no number here", "18") == "I"
    assert judge_numeric("So she earns 18 dollars (see step 4 above).", "18") == "P"       # reference present but not last -> human review
    assert numbers("2 and 3") == [2.0, 3.0]                                                # small numbers are not merged

def test_dataset_integrity_and_provenance():
    rows = [json.loads(l) for l in DS.read_text(encoding="utf-8").splitlines()]
    by = {}
    for r in rows: by.setdefault(r["kind"], []).append(r["target"])
    assert set(by) == {"en", "es", "fr", "de"} and all(len(v) == 10 for v in by.values()) and all(v == by["en"] for v in by.values())   # same problems, same answers in every language
    meta = json.loads(DS.with_suffix(".meta.json").read_text(encoding="utf-8"))
    assert "CC-BY-4.0" in meta["license"] and "452a21ad3dae5668c06ceeac21ff073e1e40f9be" in meta["provenance"] and "PENDING OPENSI REGISTRY REVIEW" in meta["status"]
    full = [json.loads(l) for l in FULL.read_text(encoding="utf-8").splitlines()]
    fb = {}
    for r in full: fb.setdefault(r["kind"], []).append(r["target"])
    assert all(len(v) == 250 and v == fb["en"] for v in fb.values())

def test_batched_numeric_run_reports_per_language_and_routes_review(tmp_path):
    raw = DS.read_text(encoding="utf-8"); rows = [json.loads(l) for l in raw.splitlines()]
    outs = [f"Resultado final: {r['target']}" for r in rows]
    outs[11] = "The reference " + rows[11]["target"] + " appears first, then I wrote 999999."      # one inconclusive
    outs[22] = "Final answer: 123456789"                                                           # one wrong
    r = run_batched(raw, name="m", version="1", sha256="x", model=mock(outs), batch_size=10, checkpoint_dir=str(tmp_path / "ck"), log_dir=str(tmp_path / "lg"), scorer_name="numeric")
    assert r["status"] == "success" and r["pending_human_review"] == 1
    assert r["by_dimension"]["es"]["needs_review"] == 1 and r["by_dimension"]["fr"]["incorrect"] == 1 and r["by_dimension"]["en"]["pass"] == 10
    assert r["metric"]["n"] == 39 and r["metric"]["correct"] == 38 and "PROVISIONAL" in " ".join(r["limitations"])
