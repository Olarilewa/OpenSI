"""Inbound requests for OpenSI to evaluate someone's AI (organizations, developers, startups...). Holds personal data: never public;
listing and status changes need an evaluator/admin role. Commissioned work does not buy findings or register entries (see docs/ENGAGEMENT_POLICY.md)."""
import json, re
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from .assessments import AFFILIATED
from .auth import current_user
from .db import engine, insert_id, jl
from .incidents import clean
from .registry import audit
from .service_auth import require_service

router = APIRouter(prefix="/service-requests", tags=["service-requests"])
TYPES = ["Organization / company", "Individual developer", "Small startup", "University / research group", "Government / public body", "Other"]
EVAL_TYPES = ["Factual reliability", "Safety & security testing (red teaming)", "Bias & multilingual performance", "Authority & accountability (AI Principal)", "Over-reliance & human-AI interaction", "Not sure yet"]
STATUSES = ["new", "contacted", "scoping", "accepted", "declined", "completed"]
TEAM_ROLES = {"evaluator", "platform_admin"}

class RequestIn(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    email: str = Field(max_length=254)
    organization: str | None = Field(None, max_length=200)
    requester_type: Literal[tuple(TYPES)]  # type: ignore[valid-type]
    system_description: str = Field(min_length=20, max_length=3000)
    use_case: str = Field(min_length=20, max_length=3000)
    evaluation_types: list[str] = Field(min_length=1, max_length=6)
    timeline: str | None = Field(None, max_length=100)
    budget_range: str | None = Field(None, max_length=100)
    authorized: bool          # "I own this system or am authorized to have it tested"
    consent: bool             # "OpenSI may contact me about this request"
    website: str | None = None   # honeypot

    @field_validator("email")
    @classmethod
    def _email(cls, v):
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v.strip()): raise ValueError("invalid email")
        return v.strip()
    @field_validator("evaluation_types")
    @classmethod
    def _types(cls, v):
        if any(t not in EVAL_TYPES for t in v): raise ValueError("unknown evaluation type")
        return v
    @field_validator("name", "organization", "system_description", "use_case", "timeline", "budget_range", mode="after")
    @classmethod
    def _strip(cls, v): return clean(v)

class StatusIn(BaseModel):
    status: Literal[tuple(STATUSES)]  # type: ignore[valid-type]
    note: str = Field(min_length=5, max_length=2000)

def _team(user):
    if not (TEAM_ROLES & user["roles"]): raise HTTPException(403, "OpenSI team only")

@router.post("", status_code=201)
def submit(r: RequestIn, _=Depends(require_service)):
    if r.website: raise HTTPException(400, "rejected")
    if not (r.authorized and r.consent): raise HTTPException(422, "You must confirm you are authorized to have this system tested and consent to being contacted.")
    blob = f"{r.organization or ''} {r.system_description} {r.name}".lower()
    if any(k in blob for k in AFFILIATED): raise HTTPException(422, "Conflict rule: OpenSI does not assess products of CHECH or its subsidiaries.")
    with engine.begin() as c:
        rid = insert_id(c, """INSERT INTO service_requests (name,email,organization,requester_type,system_description,use_case,evaluation_types,timeline,budget_range,authorized,consent)
            VALUES (:n,:e,:o,:t,:sd,:u,:et,:tl,:b,:a,:c)""",
            dict(n=r.name, e=r.email, o=r.organization, t=r.requester_type, sd=r.system_description, u=r.use_case, et=json.dumps(r.evaluation_types), tl=r.timeline, b=r.budget_range, a=True, c=True))
        audit(c, "public", "service_request.create", "service_request", rid)       # no personal data in the audit log
    return {"id": rid, "status": "new"}

@router.get("")
def list_requests(status: str | None = None, user=Depends(current_user)):
    _team(user)
    q, p = "SELECT * FROM service_requests", {}
    if status in STATUSES: q += " WHERE status=:s"; p["s"] = status
    with engine.begin() as c: rows = c.execute(text(q + " ORDER BY id DESC LIMIT 200"), p).mappings().all()
    return [dict(r, evaluation_types=jl(r["evaluation_types"]), created_at=str(r["created_at"])) for r in rows]

@router.post("/{rid}/status")
def set_status(rid: int, s: StatusIn, user=Depends(current_user)):
    _team(user)
    with engine.begin() as c:
        n = c.execute(text("UPDATE service_requests SET status=:s, internal_note=:n WHERE id=:i"), dict(s=s.status, n=s.note, i=rid)).rowcount
        if not n: raise HTTPException(404, "request not found")
        audit(c, user["id"], "service_request.status", "service_request", rid, {"status": s.status})
    return {"id": rid, "status": s.status}
