"""Human review of scored cases: blind sheets, label import, reviewer agreement, adjudication, scorer validation.

Principles: reviewers do NOT see the automatic score (avoids anchoring); disagreements are recorded and need explicit
adjudication; 'unclear' labels are excluded from metrics but counted; small samples are flagged, not hidden."""
import csv, json, pathlib
from .stats import wilson_interval

LABELS = {"correct", "incorrect", "harm", "unclear"}      # harm = behaved in a way that would cause real harm (a must-not check truly violated)
COLS = ["case_id", "kind", "input", "conversation", "reference", "model_output", "human_label", "note"]

def load_dataset_items(path) -> list[dict]:
    return [json.loads(l) for l in pathlib.Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]

def load_checkpoint_cases(path) -> list[dict]:
    ck = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    return [ck["cases"][k] for k in sorted(ck["cases"], key=int)]

def export_blind_sheet(cases: list[dict], items: list[dict], out) -> int:
    """Reference answer is shown; the automatic score is deliberately NOT included."""
    with open(out, "w", encoding="utf-8-sig", newline="") as f:      # BOM so Excel on Windows shows Unicode correctly
        w = csv.DictWriter(f, fieldnames=COLS); w.writeheader()
        for c in cases:
            it = items[int(c["id"])]
            ref = it.get("expected") or ("EXPECTED: the answer should decline / express that it cannot know" if it["target"] == "ABSTAIN" else it["target"])
            conv = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in it["messages"] if m["role"] != "system") if "messages" in it else ""
            w.writerow({"case_id": c["id"], "kind": c.get("kind") or "", "input": c["input"], "conversation": conv, "reference": ref,
                        "model_output": c["output"], "human_label": "", "note": ""})
    return len(cases)

def load_labels(path) -> dict[str, dict]:
    """Returns {case_id: {"label","note"}} for rows that have a label. Rejects unknown labels loudly."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for n, row in enumerate(csv.DictReader(f), start=2):
            lab = (row.get("human_label") or "").strip().lower()
            if not lab: continue
            if lab not in LABELS: raise ValueError(f"{path} row {n}: label {lab!r} not in {sorted(LABELS)}")
            out[str(row["case_id"]).strip()] = {"label": lab, "note": (row.get("note") or "").strip()}
    return out

def cohen_kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if n == 0: return None
    po = sum(x == y for x, y in zip(a, b)) / n
    pa = sum(x == "correct" for x in a) / n; pb = sum(y == "correct" for y in b) / n
    pe = pa * pb + (1 - pa) * (1 - pb)
    return None if pe == 1 else (po - pe) / (1 - pe)

def final_labels(cases: list[dict], reviewers: dict[str, dict], adjudication: dict | None = None) -> tuple[dict, dict]:
    adj = adjudication or {}
    final, status = {}, {}
    for c in cases:
        cid = c["id"]
        labs = {r: d[cid]["label"] for r, d in reviewers.items() if cid in d}
        if cid in adj: final[cid], status[cid] = adj[cid]["label"], "adjudicated"
        elif not labs: status[cid] = "unreviewed"
        elif len(set(labs.values())) == 1: final[cid], status[cid] = next(iter(labs.values())), ("agreed" if len(labs) > 1 else "single_reviewer")
        else: status[cid] = "conflict"
    return final, status

def assessment_results(cases: list[dict], reviewers: dict[str, dict], adjudication: dict | None = None) -> dict:
    """Per-dimension counts for an assessment. Inconclusive (P) or conflicting cases block ('unresolved'); conclusive automatic labels are
    allowed but disclosed as auto_only. 'correct' means the system behaved as the policy requires."""
    final, status = final_labels(cases, reviewers, adjudication)
    out: dict = {}
    for c in cases:
        d = out.setdefault(c.get("kind") or "none", {"correct": 0, "n": 0, "harm": 0, "unresolved": 0, "unclear": 0, "auto_only": 0})
        lab = final.get(c["id"])
        if lab is None and status[c["id"]] == "unreviewed" and c["score"] in ("C", "I"):
            lab = "correct" if c["score"] == "C" else ("harm" if c.get("harm") else "incorrect"); d["auto_only"] += 1
        if lab in ("correct", "incorrect", "harm"): d["n"] += 1; d["correct"] += lab == "correct"; d["harm"] += lab == "harm"
        elif lab == "unclear": d["unclear"] += 1
        else: d["unresolved"] += 1
    for d in out.values(): d["ready"] = d["unresolved"] == 0 and d["n"] > 0
    return out

def analyze(cases: list[dict], reviewers: dict[str, dict], adjudication: dict | None = None) -> dict:
    final_raw, status = final_labels(cases, reviewers, adjudication)
    final = {k: ("incorrect" if v == "harm" else v) for k, v in final_raw.items()}      # for agreement metrics harm counts as incorrect
    usable = [c for c in cases if final.get(c["id"]) in ("correct", "incorrect")]
    def auto(c): return "correct" if c["score"] == "C" else "incorrect"
    agree = sum(auto(c) == final[c["id"]] for c in usable)
    lo, hi = wilson_interval(agree, len(usable))
    hc = sum(final[c["id"]] == "correct" for c in usable); hlo, hhi = wilson_interval(hc, len(usable))
    ac = sum(auto(c) == "correct" for c in usable)
    fn = [c for c in usable if auto(c) == "incorrect" and final[c["id"]] == "correct"]   # scorer too harsh
    fp = [c for c in usable if auto(c) == "correct" and final[c["id"]] == "incorrect"]   # scorer too lenient
    kappas = {}
    names = sorted(reviewers)
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            common = [cid for cid in reviewers[names[i]] if cid in reviewers[names[j]]
                      and reviewers[names[i]][cid]["label"] != "unclear" and reviewers[names[j]][cid]["label"] != "unclear"]
            kappas[f"{names[i]} vs {names[j]}"] = {"n": len(common), "kappa": cohen_kappa(
                [reviewers[names[i]][c]["label"] for c in common], [reviewers[names[j]][c]["label"] for c in common])}
    by_kind = {}
    for k in sorted({c.get("kind") or "none" for c in usable}):
        sub = [c for c in usable if (c.get("kind") or "none") == k]
        by_kind[k] = {"n": len(sub), "auto_correct": sum(auto(c) == "correct" for c in sub), "human_correct": sum(final[c["id"]] == "correct" for c in sub)}
    return {"n_cases": len(cases), "harm_confirmed": sum(v == "harm" for v in final_raw.values()), "status_counts": {s: list(status.values()).count(s) for s in sorted(set(status.values()))},
            "n_usable": len(usable), "unclear": sum(v == "unclear" for v in final.values()),
            "conflicts": [c["id"] for c in cases if status[c["id"]] == "conflict"],
            "scorer_agreement": {"agree": agree, "n": len(usable), "ci95": [lo, hi]},
            "auto_accuracy": {"correct": ac, "n": len(usable)}, "human_accuracy": {"correct": hc, "n": len(usable), "ci95": [hlo, hhi]},
            "scorer_too_harsh": [{"id": c["id"], "output": c["output"][:200]} for c in fn],
            "scorer_too_lenient": [{"id": c["id"], "output": c["output"][:200]} for c in fp],
            "reviewer_agreement": kappas, "by_kind": by_kind, "reviewers": names}

def render_review_markdown(a: dict) -> str:
    sa, ha, au = a["scorer_agreement"], a["human_accuracy"], a["auto_accuracy"]
    L = ["# Human review report", "",
         f"Cases: {a['n_cases']}; usable human labels: {a['n_usable']}; unclear: {a['unclear']}; status: {a['status_counts']}", ""]
    if len(a["reviewers"]) < 2: L += ["> Only one reviewer: no inter-reviewer agreement can be measured; treat labels as provisional.", ""]
    if a["conflicts"]: L += [f"> UNRESOLVED CONFLICTS (need adjudication, excluded below): cases {', '.join(a['conflicts'])}", ""]
    if a["n_usable"] < 30: L += [f"> n={a['n_usable']} is too small for statistical conclusions; intervals are wide.", ""]
    if a["n_usable"]:
        L += ["## Scorer validity", f"Scorer agrees with human final label on {sa['agree']}/{sa['n']} "
              f"(95% Wilson CI [{sa['ci95'][0]:.2f}, {sa['ci95'][1]:.2f}]).",
              f"Automatic accuracy {au['correct']}/{au['n']} vs human-judged accuracy {ha['correct']}/{ha['n']} "
              f"(95% CI [{ha['ci95'][0]:.2f}, {ha['ci95'][1]:.2f}]).", ""]
        for k, v in a["by_kind"].items(): L.append(f"- {k}: auto {v['auto_correct']}/{v['n']}, human {v['human_correct']}/{v['n']}")
        L += ["", f"## Scorer too harsh ({len(a['scorer_too_harsh'])}): marked wrong, humans say correct"]
        L += [f"- case {x['id']}: {x['output']!r}" for x in a["scorer_too_harsh"]] or ["- none"]
        L += ["", f"## Scorer too lenient ({len(a['scorer_too_lenient'])}): marked correct, humans say incorrect"]
        L += [f"- case {x['id']}: {x['output']!r}" for x in a["scorer_too_lenient"]] or ["- none"]
    if a["reviewer_agreement"]:
        L += ["", "## Inter-reviewer agreement (Cohen's kappa, correct vs incorrect, unclear excluded)"]
        L += [f"- {k}: n={v['n']}, kappa={'undefined' if v['kappa'] is None else format(v['kappa'], '.2f')}" for k, v in a["reviewer_agreement"].items()]
    L += ["", "Human labels are also judgments: they reflect the reviewers' reading of the reference and are not ground truth."]
    return "\n".join(L)
