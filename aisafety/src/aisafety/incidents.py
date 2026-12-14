"""AI incident reporting with review statuses, public/private field separation and an audit trail.
Public sees only reviewed incidents and never the raw evidence field."""
import json, re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from .auth import current_user, require_role
from .db import engine, insert_returning, jl
from .registry import audit
from .service_auth import require_service

router = APIRouter(prefix="/incidents", tags=["incidents"])
CATEGORIES = ["Hallucination", "Discriminatory output", "Healthcare-related failure", "Financial misinformation", "Privacy violation",
              "Security vulnerability", "AI-enabled manipulation", "Over-reliance / automation failure", "Harmful autonomous action", "Misuse / unintended consequence"]
SEVERITIES = ["Low", "Moderate", "High", "Critical"]
STATUSES = ["submitted", "under_review", "evidence_requested", "verified", "partially_verified", "unverified", "disputed", "resolved"]
PUBLIC = {"verified", "partially_verified", "unverified", "disputed", "resolved"}
_CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")
def clean(v: str | None) -> str | None: return None if v is None else _CTRL.sub("", v).strip()

class IncidentIn(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=20, max_length=5000)
    occurred_on: str | None = Field(None, max_length=40)
    location: str | None = Field(None, max_length=200)
    system_name: str = Field(min_length=1, max_length=200)
    system_version: str | None = Field(None, max_length=100)
    deployment: str | None = Field(None, max_length=300)
    affected_population: str | None = Field(None, max_length=300)
    category: Literal[tuple(CATEGORIES)]  # type: ignore[valid-type]
    severity: Literal[tuple(SEVERITIES)]  # type: ignore[valid-type]
    evidence: str = Field(min_length=10, max_length=5000)     # sufficient evidence is required, never shown publicly
    source_refs: list[str] = Field(default_factory=list, max_length=10)
    reproducibility: str | None = Field(None, max_length=40)
    mitigation: str | None = Field(None, max_length=40)
    website: str | None = None                                  # honeypot: real users never fill it

    @field_validator("title", "description", "evidence", "system_name", "location", "deployment", "affected_population", "system_version", mode="after")
    @classmethod
    def _strip(cls, v): return clean(v)
    @field_validator("source_refs")
    @classmethod
    def _urls(cls, v):
        for u in v:
            if not re.match(r"^https?://[^\s]{3,500}$", u): raise ValueError("source references must be http(s) URLs")
        return v

class ReviewIn(BaseModel):
    status: str
    reason: str = Field(min_length=10, max_length=2000)

def _public(r) -> dict:
    d = {k: r[k] for k in ("id", "title", "description", "occurred_on", "location", "system_name", "system_version", "deployment",
                           "affected_population", "category", "severity", "reproducibility", "mitigation", "status")}
    d["source_refs"] = jl(r["source_refs"]); return d

@router.post("", status_code=201)
def submit(i: IncidentIn, _=Depends(require_service)):
    if i.website: raise HTTPException(400, "rejected")
    d = i.model_dump(exclude={"source_refs", "website"})
    with engine.begin() as c:
        iid = insert_returning(c, text("""INSERT INTO incidents (title,description,occurred_on,location,system_name,system_version,deployment,affected_population,
            category,severity,evidence,source_refs,reproducibility,mitigation) VALUES (:title,:description,:occurred_on,:location,:system_name,
            :system_version,:deployment,:affected_population,:category,:severity,:evidence,:refs,:reproducibility,:mitigation)"""),
            dict(d, refs=json.dumps(i.source_refs)))
        audit(c, "public", "incident.create", "incident", iid)
    return {"id": iid, "status": "submitted"}

@router.get("")
def list_public(category: str | None = None, status: str | None = None, limit: int = 50, offset: int = 0):
    limit = max(1, min(limit, 100))
    q, p = "SELECT * FROM incidents WHERE status IN (%s)" % ",".join(f"'{s}'" for s in sorted(PUBLIC)), {"l": limit, "o": max(0, offset)}
    if category: q += " AND category=:c"; p["c"] = category
    if status in PUBLIC: q += " AND status=:s"; p["s"] = status
    with engine.begin() as c: rows = c.execute(text(q + " ORDER BY id DESC LIMIT :l OFFSET :o"), p).mappings().all()
    return [_public(r) for r in rows]

@router.get("/review/queue")
def queue(user=Depends(current_user)):
    require_role(user, "reviewer")
    with engine.begin() as c: rows = c.execute(text("SELECT * FROM incidents ORDER BY id")).mappings().all()
    return [dict(_public(r), evidence=r["evidence"]) for r in rows]

@router.get("/{iid}")
def get_public(iid: int):
    with engine.begin() as c:
        r = c.execute(text("SELECT * FROM incidents WHERE id=:i"), dict(i=iid)).mappings().first()
        if not r or r["status"] not in PUBLIC: raise HTTPException(404, "incident not found")
        last = c.execute(text("SELECT reason FROM incident_reviews WHERE incident_id=:i ORDER BY id DESC LIMIT 1"), dict(i=iid)).first()
    return dict(_public(r), review_reason=last[0] if last else None)

@router.post("/{iid}/review")
def review(iid: int, rv: ReviewIn, user=Depends(current_user)):
    require_role(user, "reviewer")
    if rv.status not in STATUSES or rv.status == "submitted": raise HTTPException(422, f"status must be one of {STATUSES[1:]}")
    with engine.begin() as c:
        r = c.execute(text("SELECT status FROM incidents WHERE id=:i"), dict(i=iid)).first()
        if not r: raise HTTPException(404, "incident not found")
        c.execute(text("UPDATE incidents SET status=:s WHERE id=:i"), dict(s=rv.status, i=iid))
        c.execute(text("INSERT INTO incident_reviews (incident_id,from_status,to_status,reason,reviewer) VALUES (:i,:f,:t,:r,:u)"),
                  dict(i=iid, f=r[0], t=rv.status, r=rv.reason, u=user["id"]))
        audit(c, user["id"], "incident.review", "incident", iid, {"from": r[0], "to": rv.status})
    return {"id": iid, "status": rv.status}

@router.get("/{iid}/history")
def history(iid: int, user=Depends(current_user)):
    require_role(user, "reviewer")
    with engine.begin() as c:
        rows = c.execute(text("SELECT from_status,to_status,reason,reviewer,at FROM incident_reviews WHERE incident_id=:i ORDER BY id"), dict(i=iid)).mappings().all()
    return [dict(r) for r in rows]
