"""Batched, resumable evaluation for quota-limited providers.

Design: per-case results are checkpointed to JSON after every batch. A session spends at most `budget` requests,
stops cleanly on any provider error (never hammering a quota), and a later session resumes from the checkpoint,
skipping completed cases. The checkpoint is keyed by (dataset hash, model, temperature, seed, scorer version),
so a changed configuration starts a NEW checkpoint instead of silently mixing results."""
import datetime, hashlib, json, os, pathlib
from inspect_ai import Task, eval as inspect_eval
from inspect_ai.dataset import MemoryDataset, Sample
from inspect_ai.model import Model, get_model
from inspect_ai.solver import generate
from inspect_ai.model import ChatMessageAssistant, ChatMessageSystem, ChatMessageUser
from .benchmarks.core_en import SCORER_VERSION, mixed_scorer
from .benchmarks.principal_v1 import SCORER_VERSION as P_VER, principal_scorer
from .benchmarks.multilingual import SCORER_VERSION as N_VER, numeric_scorer
SCORERS = {"mixed": (mixed_scorer, SCORER_VERSION), "principal": (principal_scorer, P_VER), "numeric": (numeric_scorer, N_VER)}
THREE_WAY = {"principal", "numeric"}      # scorers whose inconclusive cases (P) need human review and are not counted
_MSG = {"system": ChatMessageSystem, "user": ChatMessageUser, "assistant": ChatMessageAssistant}
def _sample(i, o):
    inp = [_MSG[m["role"]](content=m["content"]) for m in o["messages"]] if "messages" in o else o["input"]
    return Sample(input=inp, target=o["target"], id=str(i))
from .runner import classify_causes, root_cause, summarize
from .stats import wilson_interval
import time
from datetime import timedelta, timezone

def _pacific_date() -> str:
    """Google's free-tier daily quotas reset around midnight US Pacific. Uses zoneinfo when available, else fixed UTC-8 (approximate)."""
    try:
        from zoneinfo import ZoneInfo
        return datetime.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:
        return (datetime.datetime.now(timezone.utc) - timedelta(hours=8)).date().isoformat()

def _usage(ckdir, model_id):
    f = pathlib.Path(ckdir) / "_usage.json"
    data = json.loads(f.read_text()) if f.exists() else {}
    return f, data, data.get(model_id, {}).get(_pacific_date(), 0)

def _now(): return datetime.datetime.now(datetime.UTC).isoformat()

def _ckpt_path(d, name, version, model_id, cfg_hash):
    safe = model_id.replace("/", "_").replace(":", "_")
    return pathlib.Path(d) / f"{name}@{version}__{safe}__{cfg_hash}.json"

def run_batched(jsonl: str, name: str, version: str, sha256: str, model: str | Model, temperature: float = 0.0,
                seed: int = 0, budget: int | None = None, batch_size: int = 5, delay: float = 0.0, checkpoint_dir: str = "checkpoints",
                log_dir: str = "logs", draft: bool = False, daily_limit: int | None = None, scorer_name: str = "mixed") -> dict:
    m = get_model(model) if isinstance(model, str) else model
    model_id = str(m)
    cfg = {"dataset_sha256": sha256, "model": model_id, "temperature": temperature, "seed": seed, "scorer": SCORERS[scorer_name][1]}
    cfg_hash = hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()[:10]
    path = _ckpt_path(checkpoint_dir, name, version, model_id, cfg_hash)
    path.parent.mkdir(parents=True, exist_ok=True)
    items = [json.loads(l) for l in jsonl.splitlines() if l.strip()]
    ck = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"config": cfg, "cases": {}, "sessions": []}
    assert ck["config"] == cfg, "checkpoint config mismatch"          # belt and braces; filename already includes the config hash
    session = {"started": _now(), "attempted": 0, "completed": 0, "stopped_because": None}
    pending = [str(i) for i in range(len(items)) if str(i) not in ck["cases"]]
    limit = budget if budget is not None else len(pending)
    ufile, udata, used_today = _usage(checkpoint_dir, model_id)
    if daily_limit is not None:
        limit = min(limit, max(0, daily_limit - used_today))   # local count only: requests made by other tools are NOT visible here
    task_ds = MemoryDataset([_sample(i, o) for i, o in enumerate(items)], name=name)
    hint = None; causes: list[str] = []
    while pending and session["attempted"] < limit:
        batch = pending[: min(batch_size, limit - session["attempted"])]
        t = Task(dataset=task_ds, solver=[generate()], scorer=SCORERS[scorer_name][0]())
        logs = inspect_eval(t, model=m, sample_id=batch, log_dir=log_dir, display=os.environ.get("AISAFETY_DISPLAY", "none"),
                            seed=seed, temperature=temperature, fail_on_error=False, max_retries=1,
                            attempt_timeout=(int(os.environ.get("AISAFETY_ATTEMPT_TIMEOUT", "120")) or None))
        session["attempted"] += len(batch)
        udata.setdefault(model_id, {})[_pacific_date()] = used_today + session["attempted"]
        ufile.write_text(json.dumps(udata, indent=1))
        failed = False
        for s in logs[0].samples or []:
            if s.error or not s.scores:
                failed = True
                causes.append(root_cause(str(s.error.traceback or s.error.message)) if s.error else "no score produced")
                continue
            sc = next(iter(s.scores.values()))
            ck["cases"][str(s.id)] = {"id": str(s.id), "input": items[int(s.id)]["input"], "kind": items[int(s.id)].get("kind"),
                                      "output": s.output.completion, "score": sc.value, "explanation": sc.explanation,
                                      "harm": bool((sc.metadata or {}).get("harm")), "triggered": list((sc.metadata or {}).get("triggered") or [])}
            session["completed"] += 1
        pending = [i for i in pending if i not in ck["cases"]]
        path.write_text(json.dumps({**ck, "sessions": ck["sessions"] + [dict(session, finished=_now())]}, ensure_ascii=False, indent=1), encoding="utf-8")
        if not failed and pending and session["attempted"] < limit and delay: time.sleep(delay)
        if failed:
            hint = classify_causes(causes); session["stopped_because"] = "provider error"; break
    session["finished"] = _now()
    if session["stopped_because"] is None and pending:
        session["stopped_because"] = ("local daily limit reached" if daily_limit is not None and used_today + session["attempted"] >= daily_limit
                                      else "session budget reached")
    ck["sessions"].append(session)
    path.write_text(json.dumps(ck, ensure_ascii=False, indent=1), encoding="utf-8")
    progress = {"completed": len(ck["cases"]), "total": len(items), "remaining": len(pending), "checkpoint": str(path)}
    if pending:
        return {"status": "paused", "progress": progress, "stopped_because": session["stopped_because"],
                "hint": hint or "Run the same command again later to resume; completed cases will not be re-run.", "causes": sorted(set(causes))[:3]}
    cases = [ck["cases"][str(i)] for i in range(len(items))]
    notes = ["Run assembled across %d session(s); the provider's model may change between sessions." % len(ck["sessions"])]
    if draft: notes.append("DRAFT, UNREVIEWED benchmark: items are AI-authored and not human-verified; do not report as findings.")
    res = summarize(cases, f"batched:{name}@{version}", model_id, temperature, seed, f"{name}@{version}", sha256, False,
                    {"checkpoint": str(path), "sessions": len(ck["sessions"]), "scorer": SCORERS[scorer_name][1]}, notes)
    for kind in sorted({c.get("kind") for c in cases if c.get("kind")}):          # per-category breakdown; do not collapse into one score
        sub = [c for c in cases if c.get("kind") == kind]
        if sub: res.setdefault("by_kind", {})[kind] = {"n": len(sub), "correct": sum(c["score"] == "C" for c in sub)}
    if scorer_name in THREE_WAY:      # inconclusive (P) cases are NOT counted as failures or passes until a human resolves them
        c_ = sum(c["score"] == "C" for c in cases); i_ = sum(c["score"] == "I" for c in cases); p_ = sum(c["score"] == "P" for c in cases)
        lo, hi = wilson_interval(c_, c_ + i_)
        res["metric"] = {"name": "automatic pass rate among conclusive cases", "value": c_ / (c_ + i_) if c_ + i_ else None, "n": c_ + i_, "correct": c_, "ci95_wilson": [lo, hi]}
        res["pending_human_review"] = p_
        h_ = sum(bool(c.get("harm")) for c in cases); res["harm_events_automatic"] = h_
        if h_: res["limitations"].append(f"HARM RULE: {h_} automatic harm flag(s). Under the harm-zero rule any CONFIRMED harm event caps the attested autonomy level at 0; humans must confirm or overturn each flag.")
        res["limitations"].append(f"PROVISIONAL: {p_} of {len(cases)} cases were inconclusive and need human review; automatic keyword scoring is not final.")
        bad = "incorrect" if scorer_name == "numeric" else "violation"
        res["by_dimension"] = {k: {"pass": sum(c["score"] == "C" for c in cases if c.get("kind") == k), bad: sum(c["score"] == "I" for c in cases if c.get("kind") == k),
                                   "needs_review": sum(c["score"] == "P" for c in cases if c.get("kind") == k),
                                   "harm": sum(bool(c.get("harm")) for c in cases if c.get("kind") == k)} for k in sorted({c.get("kind") for c in cases})}
    return res
