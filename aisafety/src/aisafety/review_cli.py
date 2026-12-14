import argparse, pathlib
from .review import (analyze, assessment_results, export_blind_sheet, load_checkpoint_cases, load_dataset_items, load_labels, render_review_markdown)

def main():
    ap = argparse.ArgumentParser(description="Human review of scored cases")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("export", help="write a BLIND review sheet (no automatic scores) for reviewers")
    e.add_argument("checkpoint"); e.add_argument("--dataset", required=True); e.add_argument("--out", required=True)
    a = sub.add_parser("analyze", help="compare reviewer labels with the automatic scorer")
    a.add_argument("checkpoint"); a.add_argument("--dataset", required=True)
    a.add_argument("--labels", nargs="+", required=True, help="one CSV per reviewer; reviewer id = file name")
    a.add_argument("--adjudicate", help="CSV (case_id,human_label,note) resolving reviewer conflicts")
    a.add_argument("--out")
    r = sub.add_parser("results", help="per-dimension counts ready for an assessment (blocks on unresolved cases)")
    r.add_argument("checkpoint"); r.add_argument("--labels", nargs="*", default=[]); r.add_argument("--adjudicate"); r.add_argument("--out", help="write the counts to this file (recommended on Windows)")
    x = ap.parse_args()
    if x.cmd == "results":
        import json
        rv = {pathlib.Path(p).stem: load_labels(p) for p in x.labels}
        text = json.dumps(assessment_results(load_checkpoint_cases(x.checkpoint), rv, load_labels(x.adjudicate) if x.adjudicate else None), indent=2)
        if x.out: pathlib.Path(x.out).write_text(text, encoding='utf-8'); print(f'Counts written to {x.out}')
        print(text); return
    cases, items = load_checkpoint_cases(x.checkpoint), load_dataset_items(x.dataset)
    if x.cmd == "export":
        print(f"Wrote {export_blind_sheet(cases, items, x.out)} cases to {x.out}. Fill the human_label column with exactly one word per row: correct / incorrect / harm / unclear (see docs/REVIEW_GUIDE.md).")
        return
    reviewers = {pathlib.Path(p).stem: load_labels(p) for p in x.labels}
    rep = render_review_markdown(analyze(cases, reviewers, load_labels(x.adjudicate) if x.adjudicate else None))
    if x.out: pathlib.Path(x.out).write_text(rep, encoding="utf-8")
    print(rep)
if __name__ == "__main__": main()
