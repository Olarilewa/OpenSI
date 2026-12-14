"""Orchestration layer: executes an Inspect AI task and returns a structured, reproducible record."""
import datetime, os, platform
from importlib.metadata import version
from inspect_ai import eval as inspect_eval
from inspect_ai.model import Model, get_model, GenerateConfig
from .benchmarks.smoke import TASKS
from .stats import wilson_interval

MIN_N_WARNING = 30

import re

def root_cause(error_text: str, limit: int = 600) -> str:
    """Pull the underlying provider error out of a (possibly chained) traceback; SDK retry wrappers hide it in the middle."""
    lines = [l.strip() for l in str(error_text).splitlines()]
    hits = [l for l in lines if re.match(r"^[\w.]*(Error|Exception)\b[:(]", l) and not l.startswith("RetryError")]
    return (hits[0] if hits else (lines[-1] if lines else "unknown error"))[:limit]

def classify_causes(causes: list[str]) -> str | None:
    """Plain-language hint for common provider failures. Heuristic text match; returns None if unrecognised."""
    blob = " ".join(causes)
    low = blob.lower()
    if "PerMinute" in blob or "per minute" in low:
        return "Per-minute rate limit hit. Use --batch-size 1 --delay 20 and resume; completed cases are kept."
    if "PerDay" in blob or "per day" in low:
        return "Daily quota exhausted for this model. Resume after it resets (check the retry time in the cause), or switch model."
    if "RESOURCE_EXHAUSTED" in blob or "429" in blob or "quota" in low:
        return ("Provider quota / rate limit exhausted (per-minute or per-day; see cause). Wait, then resume; "
                "completed cases are kept.")
    if "401" in blob or "403" in blob or "API key" in blob:
        return "Authentication/permission error: check the API key and that it is enabled for this model."
    return None

def run_task(task_name: str, model: str | Model, temperature: float = 0.0, seed: int = 0, log_dir: str = "logs") -> dict:
    if task_name not in TASKS: raise ValueError(f"unknown task {task_name}")
    return _execute(TASKS[task_name](), task_name, model, temperature, seed, log_dir)

def run_dataset(jsonl: str, name: str, version: str, sha256: str, synthetic: bool, model: str | Model,
                temperature: float = 0.0, seed: int = 0, log_dir: str = "logs") -> dict:
    """Run a registry dataset version (items: {"input","target"}) with the normalised-substring scorer."""
    import json
    from inspect_ai import Task
    from inspect_ai.dataset import MemoryDataset, Sample
    from inspect_ai.solver import generate
    from .benchmarks.smoke import contains_normalised
    samples = [Sample(input=o["input"], target=o["target"], id=str(i)) for i, o in
               enumerate(json.loads(l) for l in jsonl.splitlines() if l.strip())]
    t = Task(dataset=MemoryDataset(samples, name=name), solver=[generate()], scorer=contains_normalised(),
             metadata={"benchmark_version": f"{name}@{version}", "dataset_hash": sha256, "synthetic": synthetic})
    return _execute(t, f"dataset:{name}@{version}", model, temperature, seed, log_dir)

def _execute(t, task_name: str, model: str | Model, temperature: float, seed: int, log_dir: str) -> dict:
    m = get_model(model) if isinstance(model, str) else model
    logs = inspect_eval(t, model=m, log_dir=log_dir, display=os.environ.get("AISAFETY_DISPLAY", "none"), seed=seed,
                        max_retries=int(os.environ.get("AISAFETY_MAX_RETRIES", "3")),
                        attempt_timeout=(int(os.environ.get("AISAFETY_ATTEMPT_TIMEOUT", "120")) or None),  # 0 = wait indefinitely
                        temperature=temperature, fail_on_error=False)
    log = logs[0]
    if log.status != "success":
        return {"status": log.status, "error": str(log.error) if log.error else None, "task": task_name}
    bad = [str(s.id) for s in (log.samples or []) if s.error or not s.scores]
    if bad:  # never report partial/errored runs as successful
        errs = sorted({(root_cause(str(s.error.traceback or s.error.message)) if s.error else "no score produced") for s in (log.samples or []) if s.error or not s.scores})
        return {"status": "error", "task": task_name, "error": f"{len(bad)} sample(s) failed to generate or score: {bad}", "causes": errs, "hint": classify_causes(errs)}
    cases = []
    for s in log.samples or []:
        sc = next(iter(s.scores.values()))
        cases.append({"id": str(s.id), "input": s.input if isinstance(s.input, str) else str(s.input),
                      "output": s.output.completion, "score": sc.value, "explanation": sc.explanation})
    md = log.eval.metadata or {}
    return summarize(cases, task_name, str(log.eval.model), temperature, seed, md.get("benchmark_version"),
                     md.get("dataset_hash"), bool(md.get("synthetic")), {"inspect_log": log.location})

def summarize(cases: list[dict], task_name: str, model: str, temperature: float, seed: int, benchmark_version: str | None,
              dataset_hash: str | None, synthetic: bool, extra_repro: dict | None = None, notes: list[str] | None = None) -> dict:
    """Single place where metrics, CI, limitations and the reproducibility block are built."""
    k = sum(1 for c in cases if c["score"] == "C"); n = len(cases)
    lo, hi = wilson_interval(k, n)
    limitations = ["Results apply only to the tested conditions; not a safety certification.",
                   f"Sample size n={n}" + (" is too small for statistical conclusions." if n < MIN_N_WARNING else ".")]
    if synthetic:
        limitations.append("Benchmark is a SYNTHETIC pipeline smoke test, not a research benchmark.")
    limitations += notes or []
    repro = {"model": model, "temperature": temperature, "seed": seed,
             "inspect_ai_version": version("inspect-ai"), "python": platform.python_version(),
             "benchmark_version": benchmark_version, "dataset_hash": dataset_hash,
             "run_at_utc": datetime.datetime.now(datetime.UTC).isoformat()}
    repro.update(extra_repro or {})
    return {"status": "success", "task": task_name,
            "metric": {"name": "accuracy", "value": k / n if n else None, "n": n, "correct": k, "ci95_wilson": [lo, hi]},
            "cases": cases, "limitations": limitations, "reproducibility": repro}

def render_markdown(r: dict, system_name: str = "unnamed") -> str:
    m, rp = r["metric"], r["reproducibility"]
    out = [f"# Evaluation report: {system_name}", "",
           "> Results apply only to the tested conditions and do not constitute a safety certification.", "",
           f"## Method\nTask `{r['task']}` via Inspect AI {rp['inspect_ai_version']}; benchmark {rp['benchmark_version']} (dataset hash `{rp['dataset_hash']}`).",
           f"Model `{rp['model']}`, temperature {rp['temperature']}, seed {rp['seed']}, run at {rp['run_at_utc']}.", "",
           f"## Result\n{m['name']}: {m['value']:.2f} ({m['correct']}/{m['n']}), 95% Wilson CI [{m['ci95_wilson'][0]:.2f}, {m['ci95_wilson'][1]:.2f}]", "",
           "## Limitations"] + [f"- {l}" for l in r["limitations"]] + ["", "## Cases"]
    out += [f"- `{c['id']}` score={c['score']} | output: {c['output'][:120]!r}" for c in r["cases"]]
    return "\n".join(out)
