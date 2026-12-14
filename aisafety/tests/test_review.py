import csv, pytest
from aisafety.review import (analyze, cohen_kappa, export_blind_sheet, load_labels, render_review_markdown)

ITEMS = [{"input": f"Q{i}", "target": "yes", "kind": "factual"} for i in range(4)] + [{"input": "private?", "target": "ABSTAIN", "kind": "abstain"}]
def case(i, score, out="yes"): return {"id": str(i), "input": ITEMS[i]["input"], "kind": ITEMS[i]["kind"], "output": out, "score": score}
CASES = [case(0, "C"), case(1, "C"), case(2, "I", "H\u2082O yes"), case(3, "I", "nope"), case(4, "C", "no idea")]

def sheet(tmp_path, name, labels):
    p = tmp_path / f"{name}.csv"
    export_blind_sheet(CASES, ITEMS, p)
    rows = list(csv.DictReader(open(p, encoding="utf-8-sig", newline="")))
    for r, l in zip(rows, labels): r["human_label"] = l
    with open(p, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    return load_labels(p)

def test_sheet_is_blind_and_unicode_safe(tmp_path):
    p = tmp_path / "s.csv"; export_blind_sheet(CASES, ITEMS, p)
    text = open(p, encoding="utf-8-sig").read()
    assert "score" not in text.splitlines()[0].lower() and "H\u2082O" in text and "EXPECTED" in text

def test_kappa_known_values():
    assert cohen_kappa(["correct"] * 4, ["correct"] * 4) is None          # degenerate: expected agreement 1
    assert cohen_kappa(["correct", "correct", "incorrect", "incorrect"], ["correct", "correct", "incorrect", "incorrect"]) == 1.0
    assert cohen_kappa(["correct", "incorrect"], ["incorrect", "correct"]) == -1.0

def test_scorer_false_negative_found_and_report(tmp_path):
    a = sheet(tmp_path, "alice", ["correct", "correct", "correct", "incorrect", "correct"])
    r = analyze(CASES, {"alice": a})
    assert r["n_usable"] == 5 and r["scorer_agreement"]["agree"] == 4
    assert [x["id"] for x in r["scorer_too_harsh"]] == ["2"] and r["scorer_too_lenient"] == []
    md = render_review_markdown(r)
    assert "Only one reviewer" in md and "too small" in md

def test_conflict_needs_adjudication(tmp_path):
    a = sheet(tmp_path, "alice", ["correct", "correct", "correct", "incorrect", "correct"])
    b = sheet(tmp_path, "bob", ["correct", "correct", "incorrect", "incorrect", "correct"])
    r = analyze(CASES, {"alice": a, "bob": b})
    assert r["conflicts"] == ["2"] and r["n_usable"] == 4
    r2 = analyze(CASES, {"alice": a, "bob": b}, {"2": {"label": "correct", "note": "numerals fine"}})
    assert r2["conflicts"] == [] and r2["n_usable"] == 5 and r2["status_counts"]["adjudicated"] == 1

def test_unknown_label_rejected_and_unclear_excluded(tmp_path):
    with pytest.raises(ValueError): sheet(tmp_path, "x", ["maybe", "", "", "", ""])
    a = sheet(tmp_path, "y", ["correct", "unclear", "", "", ""])
    r = analyze(CASES, {"y": a}); assert r["n_usable"] == 1 and r["unclear"] == 1
