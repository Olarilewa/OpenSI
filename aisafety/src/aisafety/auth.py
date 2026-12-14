"""Authentication. Production: verifies Supabase-issued JWTs (HS256, SUPABASE_JWT_SECRET); roles come from OUR database, never from the token.
Dev: header stub, only when AISAFETY_DEV_AUTH=1. Verified with locally signed tokens; NOT yet tested against a live Supabase project."""
import os
import jwt
from fastapi import Header, HTTPException
from sqlalchemy import text
from .db import engine

def _load(uid: str) -> tuple[set[str], str | None]:
    with engine.begin() as c:
        roles = {r[0] for r in c.execute(text("SELECT role FROM user_platform_roles WHERE user_id=:u"), dict(u=uid))}
        p = c.execute(text("SELECT display_name FROM profiles WHERE id=:u"), dict(u=uid)).first()
    return roles, (p[0] if p else None)

def current_user(authorization: str | None = Header(None), x_dev_user: str | None = Header(None),
                 x_dev_roles: str | None = Header(None), x_dev_name: str | None = Header(None)):
    secret = os.environ.get("SUPABASE_JWT_SECRET", "")
    if authorization and authorization.startswith("Bearer ") and secret:
        try:
            claims = jwt.decode(authorization[7:].strip(), secret, algorithms=["HS256"], audience="authenticated")
        except jwt.PyJWTError:
            raise HTTPException(401, "invalid or expired token")
        uid = str(claims.get("sub", ""))
        if not uid: raise HTTPException(401, "invalid token")
        roles, name = _load(uid)
        return {"id": uid, "roles": roles, "name": name or claims.get("email") or uid}
    if os.environ.get("AISAFETY_DEV_AUTH") == "1":
        if not x_dev_user: raise HTTPException(401, "missing identity")
        return {"id": x_dev_user, "roles": set((x_dev_roles or "").split(",")), "name": x_dev_name or x_dev_user}
    raise HTTPException(401 if secret else 501, "authentication required" if secret else "authentication not implemented; dev auth disabled")

def require_role(user, role):
    if role not in user["roles"]: raise HTTPException(403, f"requires role {role}")
