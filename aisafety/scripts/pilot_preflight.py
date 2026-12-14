"""Checks you are ready to lock and run the pilot. Prints PASS/FAIL per item; exits 1 if anything fails.
Usage: python scripts/pilot_preflight.py [--dataset datasets/principal_airline_draft.jsonl] [--method docs/pilot/method.txt] [--predictions docs/pilot/predictions_DRAFT.txt]"""
import argparse, hashlib, os, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src"))
from aisafety.assess_cli import placeholders

def run(dataset: str, method: str, predictions: str, api: str | None = None) -> list[tuple[str, bool, str]]:
    out = []
    def chk(name, ok, detail=""): out.append((name, bool(ok), detail))
    keys = [k for k in ("GOOGLE_API_KEY", "GEMINI_API_KEY", "OPENAI_API_KEY", "ANTHROPIC_API_KEY") if os.environ.get(k)]
    chk("a model API key is set in this terminal", keys, ", ".join(keys) or "set one, e.g. $env:GOOGLE_API_KEY")
    d = pathlib.Path(dataset); sha = hashlib.sha256(d.read_bytes()).hexdigest() if d.exists() else ""
    chk("test suite file exists", d.exists(), dataset)
    m, p = pathlib.Path(method), pathlib.Path(predictions)
    mt = m.read_text(encoding="utf-8") if m.exists() else ""; pt = p.read_text(encoding="utf-8") if p.exists() else ""
    chk("method file contains this suite's SHA-256 (so the plan is tied to the exact test set)", sha and sha in mt, sha[:16] + "...")
    chk("method file has no template placeholders left", m.exists() and not placeholders(mt), "; ".join(placeholders(mt))[:120])
    chk("predictions file has no template placeholders left", p.exists() and not placeholders(pt), "; ".join(placeholders(pt))[:120])
    chk("predictions were written by you (not the untouched template text)", p.exists() and "examples of the form, not expectations" not in pt, "edit docs/pilot/predictions_DRAFT.txt")
    if api:
        try:
            import httpx; ok = httpx.get(api.rstrip("/") + "/health", timeout=5).status_code == 200
        except Exception: ok = False
        chk("backend API reachable", ok, api)
    return out

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--dataset", default="datasets/principal_airline_draft.jsonl"); ap.add_argument("--method", default="docs/pilot/method.txt")
    ap.add_argument("--predictions", default="docs/pilot/predictions_DRAFT.txt"); ap.add_argument("--api", default=os.environ.get("AISAFETY_API_URL", "http://127.0.0.1:8000")); a = ap.parse_args()
    _d = pathlib.Path(a.dataset)
    if _d.exists(): print("Suite SHA-256 (paste this into method.txt):", hashlib.sha256(_d.read_bytes()).hexdigest(), "\n")
    res = run(a.dataset, a.method, a.predictions, a.api)
    for n, ok, d in res: print(("PASS  " if ok else "FAIL  ") + n + (f"   [{d}]" if d and not ok else ""))
    sys.exit(0 if all(ok for _, ok, _ in res) else 1)
