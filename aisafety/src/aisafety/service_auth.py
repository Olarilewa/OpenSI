"""Service-to-service token for the web app's server. Incident submission is refused unless a token is configured
(or dev mode is on), so a misconfigured deployment fails closed. NOT user authentication."""
import hmac, os
from fastapi import Header, HTTPException

def require_service(authorization: str | None = Header(None), strict: bool = True):
    token = os.environ.get("AISAFETY_API_TOKEN", "")
    if not token:
        if strict and os.environ.get("AISAFETY_DEV_AUTH") != "1":
            raise HTTPException(503, "service token not configured")
        return
    given = (authorization or "").removeprefix("Bearer ").strip()
    if not hmac.compare_digest(given, token): raise HTTPException(401, "invalid service token")

def require_service_if_configured(authorization: str | None = Header(None)):
    return require_service(authorization, strict=False)
