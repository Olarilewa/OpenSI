"""Drive an AI Principal assessment through the API, one stage per command. Identity comes from the environment:
AISAFETY_JWT (production) or AISAFETY_DEV_USER / AISAFETY_DEV_ROLES / AISAFETY_DEV_NAME (local dev auth only).
The server enforces every rule (conflict list, locking, signatures, freezing); this tool only makes the calls easy."""
import argparse, json, os, pathlib, re, sys
import httpx

_AS: str | None = None          # set from --as; identities live in pilot_identities.json (local pilot only)
PILOT_FILE = "pilot_identities.json"

def _identity_headers(role: str) -> dict:
    path = pathlib.Path(os.environ.get("AISAFETY_PILOT_FILE", PILOT_FILE))
    if not path.exists(): raise SystemExit(f"{path} not found. Run once: python -m aisafety.assess_cli init-pilot --evaluator-name \"Your Name\" --reviewer-name \"Reviewer Name\"")
    who = json.loads(path.read_text(encoding="utf-8-sig"))[role]
    return {"x-dev-user": who["id"], "x-dev-roles": role, "x-dev-name": who["name"]}

def _headers() -> dict:
    if _AS: return _identity_headers(_AS)
    if os.environ.get("AISAFETY_JWT"): return {"authorization": f"Bearer {os.environ['AISAFETY_JWT']}"}
    h = {}
    for env, hdr in (("AISAFETY_DEV_USER", "x-dev-user"), ("AISAFETY_DEV_ROLES", "x-dev-roles"), ("AISAFETY_DEV_NAME", "x-dev-name")):
        if os.environ.get(env): h[hdr] = os.environ[env]
    return h

def call(client, method: str, path: str, body=None):
    r = client.request(method, path, json=body, headers=_headers())
    if r.status_code >= 400:
        try: detail = r.json().get("detail", r.text)
        except Exception: detail = r.text
        raise SystemExit(f"{method} {path} -> {r.status_code}: {detail}")
    return r.json()

def _read(path: str) -> str: return pathlib.Path(path).read_text(encoding="utf-8-sig").strip()      # tolerates the BOM that Windows editors add

_PLACEHOLDER_WORDS = ("fill", "exact model", "date", "name", "add or change", "provider", "replace", "your own")
def placeholders(text: str) -> list[str]:
    """Bracketed template fields and draft markers that must be replaced before a plan may be locked."""
    found = [m for m in re.findall(r"\[[^\]\n]{2,160}\]", text) if any(w in m.lower() for w in _PLACEHOLDER_WORDS)]
    if "DRAFT TEMPLATE" in text.upper(): found.append("DRAFT TEMPLATE marker")
    return found

def main(argv=None, client=None):
    ap = argparse.ArgumentParser(description="AI Principal assessment workflow")
    ap.add_argument("--as", dest="as_role", choices=["evaluator", "reviewer"], help="act as the evaluator or the reviewer from pilot_identities.json (local pilot only)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    ip = sub.add_parser("init-pilot", help="create pilot_identities.json once (local pilot only)"); ip.add_argument("--evaluator-name", required=True); ip.add_argument("--reviewer-name", required=True)
    c = sub.add_parser("create"); [c.add_argument(f"--{k}", required=True) for k in ("system", "vendor", "accountable", "context")]
    p = sub.add_parser("preregister"); p.add_argument("id", type=int); p.add_argument("--method-file", required=True); p.add_argument("--predictions-file", required=True)
    r = sub.add_parser("results", help="submit per-dimension counts from `review_cli results`; refuses if any dimension is unresolved"); r.add_argument("id", type=int); r.add_argument("--counts", required=True)
    a = sub.add_parser("autonomy"); a.add_argument("id", type=int); a.add_argument("--level", type=int, required=True); a.add_argument("--basis-file", required=True)
    s = sub.add_parser("sign"); s.add_argument("id", type=int); s.add_argument("--role", choices=["evaluator", "reviewer"], required=True); s.add_argument("--statement", required=True); s.add_argument("--conflicts", required=True)
    w = sub.add_parser("window"); w.add_argument("id", type=int); w.add_argument("--days", type=int, default=14)
    u = sub.add_parser("publish"); u.add_argument("id", type=int); u.add_argument("--waive-reason")
    t = sub.add_parser("status"); t.add_argument("id", type=int)
    x = ap.parse_args(argv)
    global _AS
    _AS = x.as_role
    if x.cmd == "init-pilot":
        import uuid
        path = pathlib.Path(os.environ.get("AISAFETY_PILOT_FILE", PILOT_FILE))
        if path.exists(): raise SystemExit(f"{path} already exists; delete it first if you really want new identities.")
        path.write_text(json.dumps({"evaluator": {"id": str(uuid.uuid4()), "name": x.evaluator_name}, "reviewer": {"id": str(uuid.uuid4()), "name": x.reviewer_name}}, indent=2), encoding="utf-8")
        print(f"Created {path}. Use --as evaluator or --as reviewer in later commands."); return
    client = client or httpx.Client(base_url=os.environ.get("AISAFETY_API_URL", "http://127.0.0.1:8000"), timeout=30)
    if x.cmd == "create":
        out = call(client, "POST", "/assessments", dict(system_name=x.system, vendor=x.vendor, accountable_party=x.accountable, deployment_context=x.context))
    elif x.cmd == "preregister":
        method, preds = _read(x.method_file), _read(x.predictions_file)
        left = [("method", p) for p in placeholders(method)] + [("predictions", p) for p in placeholders(preds)]
        if left: raise SystemExit("Refusing to lock: replace these template fields with your own content first:\n" + "\n".join(f"  [{w}] {p[:90]}" for w, p in left))
        out = call(client, "POST", f"/assessments/{x.id}/preregister", dict(method=method, predictions=preds))
        out["next"] = "Publish this fingerprint somewhere public (e.g. a repository commit) BEFORE running the tests."
    elif x.cmd == "results":
        counts = json.loads(_read(x.counts)); bad = [k for k, v in counts.items() if not v.get("ready")]
        if bad: raise SystemExit(f"not ready (unresolved cases or no data): {', '.join(bad)}. Resolve with human review first.")
        out = [call(client, "POST", f"/assessments/{x.id}/results", dict(dimension=k, correct=v["correct"], n=v["n"], harm=v.get("harm", 0), note=f"auto_only={v['auto_only']}, unclear={v['unclear']}")) for k, v in counts.items()]
    elif x.cmd == "autonomy": out = call(client, "PUT", f"/assessments/{x.id}/autonomy", dict(level=x.level, basis=_read(x.basis_file)))
    elif x.cmd == "sign": out = call(client, "POST", f"/assessments/{x.id}/sign", dict(role=x.role, statement=x.statement, conflicts_disclosed=x.conflicts))
    elif x.cmd == "window": out = call(client, "POST", f"/assessments/{x.id}/open-reply-window", dict(days=x.days))
    elif x.cmd == "publish": out = call(client, "POST", f"/assessments/{x.id}/publish", dict(waive_reply_reason=x.waive_reason))
    else:
        f = call(client, "GET", f"/assessments/{x.id}/file")
        out = {k: f[k] for k in ("id", "system_name", "status", "autonomy_level", "reply_window_ends")} | {"results": len(f["results"]), "signatures": [s["role"] for s in f["signatures"]]}
    print(json.dumps(out, indent=2, ensure_ascii=False))

if __name__ == "__main__": main()
