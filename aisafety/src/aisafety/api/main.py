import json, os
from fastapi import FastAPI, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from sqlalchemy import text
from ..db import engine, insert_returning, jl, IS_PG
from ..registry import router as datasets_router
from ..incidents import router as incidents_router
from ..publicapi import router as public_router
from ..assessments import router as assessments_router
from ..service_requests import router as service_requests_router
from ..service_auth import require_service_if_configured
from ..runner import run_task, run_dataset, render_markdown
from ..auth import current_user
from fastapi import Depends
from ..benchmarks.smoke import TASKS

app = FastAPI(title="AI Safety Eval Platform", version="0.0.1")
app.include_router(datasets_router)
app.include_router(incidents_router)
app.include_router(public_router)
app.include_router(assessments_router)
app.include_router(service_requests_router)

class RunRequest(BaseModel):
    system_name: str
    task: str
    model: str            # e.g. "anthropic/<model>"; credentials come from server env vars, never request bodies
    temperature: float = 0.0
    seed: int = 0

@app.get("/health")
def health(): return {"ok": True}

@app.get("/benchmarks")
def benchmarks(): return [{"task": k, "synthetic": True} for k in TASKS]

@app.post("/runs", dependencies=[Depends(require_service_if_configured)])
def create_run(req: RunRequest):
    if req.task not in TASKS: raise HTTPException(422, "unknown task")
    res = run_task(req.task, req.model, req.temperature, req.seed)  # synchronous in MVP; Celery in Phase 1b
    with engine.begin() as c:
        rid = insert_returning(c, text("INSERT INTO stored_runs (system_name,task,model,status,result) VALUES (:s,:t,:m,:st,:r)"),
                        dict(s=req.system_name, t=req.task, m=req.model, st=res["status"], r=json.dumps(res)))
    return {"id": rid, "status": res["status"]}

class DatasetRunRequest(BaseModel):
    system_name: str
    dataset_id: int
    version: str
    model: str
    temperature: float = 0.0
    seed: int = 0

@app.post("/runs/dataset")
def create_dataset_run(req: DatasetRunRequest, user=Depends(current_user)):
    """Runs only APPROVED dataset versions, pinned by content hash, so results are reproducible and trusted-data-only."""
    if IS_PG: raise HTTPException(501, "dataset registry is not yet ported to PostgreSQL")
    with engine.begin() as c:
        row = c.execute(text("""SELECT d.name, d.review, v.content, v.content_sha256, v.synthetic FROM datasets d
            JOIN dataset_versions v ON v.dataset_id = d.id WHERE d.id=:i AND v.version=:v"""), dict(i=req.dataset_id, v=req.version)).first()
    if not row: raise HTTPException(404, "dataset version not found")
    name, review, content, sha, synthetic = row
    if review != "approved": raise HTTPException(403, "dataset is not approved")
    res = run_dataset(content, name, req.version, sha, bool(synthetic), req.model, req.temperature, req.seed)
    with engine.begin() as c:
        rid = insert_returning(c, text("INSERT INTO stored_runs (system_name,task,model,status,result) VALUES (:s,:t,:m,:st,:r)"),
                        dict(s=req.system_name, t=f"dataset:{name}@{req.version}", m=req.model, st=res["status"], r=json.dumps(res)))
    return {"id": rid, "status": res["status"]}

def _get(rid):
    with engine.begin() as c:
        row = c.execute(text("SELECT system_name,result FROM stored_runs WHERE id=:i"), dict(i=rid)).first()
    if not row: raise HTTPException(404, "run not found")
    return row[0], jl(row[1])

@app.get("/runs/{rid}")
def get_run(rid: int): return _get(rid)[1]

@app.get("/runs/{rid}/report", response_class=PlainTextResponse)
def report(rid: int):
    name, r = _get(rid)
    if r["status"] != "success": raise HTTPException(409, "run did not succeed")
    return render_markdown(r, name)
