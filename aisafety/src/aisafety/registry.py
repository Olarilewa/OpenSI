import hashlib, json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from .db import engine, IS_PG
from .auth import current_user, require_role

def _sqlite_only():
    if IS_PG: raise HTTPException(501, "dataset registry is not yet ported to PostgreSQL")

router = APIRouter(prefix="/datasets", tags=["datasets"], dependencies=[Depends(_sqlite_only)])
MAX_BYTES, MAX_ITEMS = 5_000_000, 50_000
STATES = {"approved", "rejected", "under_review"}

class DatasetIn(BaseModel):
    name: str = Field(min_length=1, max_length=200); description: str = Field(min_length=1)
    maintainer: str = Field(min_length=1); source_url: str | None = None; license: str = Field(min_length=1)
    languages: list[str] = Field(min_length=1); geographic_coverage: list[str] = []
    intended_purpose: str = Field(min_length=1); limitations: str = Field(min_length=1)
    methodology: str = Field(min_length=1); provenance: str = Field(min_length=1)

class VersionIn(BaseModel):
    version: str = Field(min_length=1, max_length=50)
    jsonl: str            # one JSON object per line with string fields "input" and "target"
    synthetic: bool = False

class ReviewIn(BaseModel):
    state: str; note: str = Field(min_length=1)   # reviewers must document why

def audit(c, actor, action, entity, eid, detail=None):
    c.execute(text("INSERT INTO audit_logs (actor,action,entity,entity_id,detail) VALUES (:a,:ac,:e,:i,:d)"),
              dict(a=actor, ac=action, e=entity, i=str(eid), d=json.dumps(detail or {})))

def validate_jsonl(raw: str) -> int:
    """Datasets are untrusted input: bound size, parse strictly, never execute anything."""
    if len(raw.encode()) > MAX_BYTES: raise HTTPException(413, "dataset too large")
    n = 0
    for i, line in enumerate(raw.splitlines(), 1):
        if not line.strip(): continue
        try: obj = json.loads(line)
        except json.JSONDecodeError: raise HTTPException(422, f"line {i}: invalid JSON")
        if not (isinstance(obj, dict) and isinstance(obj.get("input"), str) and isinstance(obj.get("target"), str)):
            raise HTTPException(422, f"line {i}: need string fields 'input' and 'target'")
        n += 1
        if n > MAX_ITEMS: raise HTTPException(413, "too many items")
    if n == 0: raise HTTPException(422, "no items")
    return n

@router.post("", status_code=201)
def create_dataset(d: DatasetIn, user=Depends(current_user)):
    with engine.begin() as c:
        did = c.execute(text("""INSERT INTO datasets (name,description,maintainer,source_url,license,languages,geographic_coverage,
            intended_purpose,limitations,methodology,provenance,created_by) VALUES (:name,:description,:maintainer,:source_url,:license,
            :l,:g,:intended_purpose,:limitations,:methodology,:provenance,:u)"""),
            dict(**d.model_dump(exclude={"languages", "geographic_coverage"}), l=json.dumps(d.languages), g=json.dumps(d.geographic_coverage), u=user["id"])).lastrowid
        audit(c, user["id"], "dataset.create", "dataset", did)
    return {"id": did, "review": "submitted"}   # NOT trusted/public until approved

def _owner_or_none(c, did):
    r = c.execute(text("SELECT created_by FROM datasets WHERE id=:i"), dict(i=did)).first()
    if not r: raise HTTPException(404, "dataset not found")
    return r[0]

@router.post("/{did}/versions", status_code=201)
def add_version(did: int, v: VersionIn, user=Depends(current_user)):
    n = validate_jsonl(v.jsonl)
    sha = hashlib.sha256(v.jsonl.encode()).hexdigest()
    with engine.begin() as c:
        if _owner_or_none(c, did) != user["id"]: raise HTTPException(403, "only the dataset owner can add versions")
        if c.execute(text("SELECT 1 FROM dataset_versions WHERE dataset_id=:d AND version=:v"), dict(d=did, v=v.version)).first():
            raise HTTPException(409, "version exists; versions are immutable, create a new one")
        c.execute(text("INSERT INTO dataset_versions (dataset_id,version,content_sha256,item_count,synthetic,content) VALUES (:d,:v,:s,:n,:y,:c)"),
                  dict(d=did, v=v.version, s=sha, n=n, y=int(v.synthetic), c=v.jsonl))
        audit(c, user["id"], "dataset.version.create", "dataset", did, {"version": v.version, "sha256": sha})
    return {"version": v.version, "content_sha256": sha, "item_count": n}

@router.get("")
def list_datasets():
    """Public: approved datasets only."""
    with engine.begin() as c:
        rows = c.execute(text("SELECT id,name,license,languages,review FROM datasets WHERE review='approved'")).mappings().all()
    return [dict(r, languages=json.loads(r["languages"])) for r in rows]

@router.get("/{did}")
def get_dataset(did: int, user=Depends(current_user)):
    with engine.begin() as c:
        r = c.execute(text("SELECT * FROM datasets WHERE id=:i"), dict(i=did)).mappings().first()
        if not r: raise HTTPException(404, "dataset not found")
        if r["review"] != "approved" and r["created_by"] != user["id"] and "reviewer" not in user["roles"]:
            raise HTTPException(404, "dataset not found")
        vs = c.execute(text("SELECT version,content_sha256,item_count,synthetic FROM dataset_versions WHERE dataset_id=:i"), dict(i=did)).mappings().all()
    return dict(r, languages=json.loads(r["languages"]), geographic_coverage=json.loads(r["geographic_coverage"]), versions=[dict(v) for v in vs])

@router.post("/{did}/review")
def review(did: int, rv: ReviewIn, user=Depends(current_user)):
    require_role(user, "reviewer")
    if rv.state not in STATES: raise HTTPException(422, f"state must be one of {sorted(STATES)}")
    with engine.begin() as c:
        owner = _owner_or_none(c, did)
        if owner == user["id"]: raise HTTPException(403, "reviewers cannot review their own submissions")
        c.execute(text("UPDATE datasets SET review=:s, review_note=:n WHERE id=:i"), dict(s=rv.state, n=rv.note, i=did))
        audit(c, user["id"], "dataset.review", "dataset", did, {"state": rv.state, "note": rv.note})
    return {"id": did, "review": rv.state}
