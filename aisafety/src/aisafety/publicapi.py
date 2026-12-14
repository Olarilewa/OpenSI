"""Read-only public API for published evaluation runs. Only runs explicitly marked public are exposed."""
import json
from fastapi import APIRouter, HTTPException
from sqlalchemy import text
from .db import engine, insert_returning, jl

router = APIRouter(prefix="/public", tags=["public"])

def save_run(system_name: str, result: dict, model: str | None = None, visibility: str = "private") -> int:
    with engine.begin() as c:
        return insert_returning(c, text("INSERT INTO stored_runs (system_name,task,model,status,result,visibility) VALUES (:s,:t,:m,:st,:r,:v)"),
                         dict(s=system_name, t=result.get("task", ""), m=model or result.get("reproducibility", {}).get("model", ""),
                              st=result.get("status", ""), r=json.dumps(result), v=visibility))

def _summary(row) -> dict:
    r = jl(row["result"]); m, rp = r["metric"], r["reproducibility"]
    return {"id": row["id"], "system_name": row["system_name"], "model": row["model"], "task": r["task"], "accuracy": m["value"], "correct": m["correct"],
            "n": m["n"], "ci95": m["ci95_wilson"], "benchmark_version": rp.get("benchmark_version"), "run_at": rp.get("run_at_utc"),
            "synthetic": any("SYNTHETIC" in l for l in r["limitations"]), "draft": any("DRAFT" in l for l in r["limitations"])}

@router.get("/runs")
def public_runs():
    with engine.begin() as c:
        rows = c.execute(text("SELECT * FROM stored_runs WHERE visibility='public' AND status='success' ORDER BY id DESC LIMIT 100")).mappings().all()
    return [_summary(r) for r in rows]

@router.get("/runs/{rid}")
def public_run(rid: int):
    with engine.begin() as c:
        row = c.execute(text("SELECT * FROM stored_runs WHERE id=:i AND visibility='public' AND status='success'"), dict(i=rid)).mappings().first()
    if not row: raise HTTPException(404, "report not found")
    return dict(jl(row["result"]), id=row["id"], system_name=row["system_name"])
