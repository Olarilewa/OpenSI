import argparse, hashlib, json, pathlib, sys
from .batch import run_batched
from .runner import render_markdown

def main():
    ap = argparse.ArgumentParser(description="Resumable batched evaluation (quota-friendly).")
    ap.add_argument("dataset"); ap.add_argument("model")
    ap.add_argument("--budget", type=int, default=15, help="max requests this session (free tiers are often ~20/day/model)")
    ap.add_argument("--batch-size", type=int, default=5)
    ap.add_argument("--delay", type=float, default=0, help="seconds to wait between batches (helps with per-minute limits)")
    ap.add_argument("--daily-limit", type=int, default=None, help="stop before this many requests per model per (Pacific) day, counted locally; leave a margin below the provider cap")
    ap.add_argument("--save-db", metavar="SYSTEM_NAME", help="store the finished run as a PRIVATE run in the database")
    ap.add_argument("--scorer", choices=["mixed", "principal", "numeric"], default="mixed")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    p = pathlib.Path(a.dataset); raw = p.read_text(encoding="utf-8")
    meta = json.loads(p.with_suffix(".meta.json").read_text(encoding="utf-8")) if p.with_suffix(".meta.json").exists() else {}
    name, version = meta.get("name", p.stem), meta.get("version", "0")
    sha = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    print(f"{name}@{version} sha256={sha[:12]} model={a.model} budget={a.budget}", file=sys.stderr)
    r = run_batched(raw, name, version, sha, a.model, budget=a.budget, batch_size=a.batch_size, delay=a.delay, daily_limit=a.daily_limit, scorer_name=a.scorer, draft="DRAFT" in meta.get("status", ""))
    if r["status"] == "paused":
        pr = r["progress"]
        print(f"PAUSED: {pr['completed']}/{pr['total']} done, {pr['remaining']} remaining ({r['stopped_because']}).\n{r['hint']}\nCause: {r['causes']}\nCheckpoint: {pr['checkpoint']}")
        return
    if a.save_db:
        from .publicapi import save_run
        print("saved as private run", save_run(a.save_db, r), "(publish with: python -m aisafety.runs_cli publish <id>)")
    print(json.dumps(r, indent=2, ensure_ascii=False) if a.json else render_markdown(r, a.model)
          + "\n\n## By category\n" + "\n".join(f"- {k}: {v['correct']}/{v['n']}" for k, v in r.get("by_kind", {}).items())
          + ("\n\n## By category (provisional)\n" + "\n".join(f"- {k}: pass {v['pass']}, {'incorrect' if 'incorrect' in v else 'violation'} {v.get('incorrect', v.get('violation'))}, needs review {v['needs_review']}, harm flags {v.get('harm', 0)}" for k, v in r["by_dimension"].items())
             + f"\n\n{r['pending_human_review']} case(s) need human review before results can enter an assessment." if "by_dimension" in r else "")
          + f"\n\nCheckpoint file (you need this name for the next steps): {r['reproducibility']['checkpoint']}")
if __name__ == "__main__": main()
