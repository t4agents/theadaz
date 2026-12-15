"""Mock claims system, deployed as its own service behind internal ingress.

Contract (what the AI service's HttpClaimsClient expects):
  GET /claims/{claim_id}   headers: x-apikey (gateway key), X-User-Id (end user's object id)
  200 -> claim JSON | 401 bad key | 404 unknown or not owned by X-User-Id
"""

import hmac
import os

from fastapi import FastAPI, Header, HTTPException


def _seed_claims(demo_owner_id: str) -> dict[str, dict[str, str]]:
    return {
        "CLM-1001": {
            "claim_id": "CLM-1001",
            "owner": demo_owner_id,
            "status": "In review",
            "last_updated": "2026-12-10",
            "adjuster": "Jordan Lee",
            "next_step": "Awaiting contractor estimate",
        },
        "CLM-1002": {
            "claim_id": "CLM-1002",
            "owner": demo_owner_id,
            "status": "Approved",
            "last_updated": "2026-12-08",
            "adjuster": "Jordan Lee",
            "next_step": "Payment will be issued within 10 business days",
        },
        "CLM-2001": {
            "claim_id": "CLM-2001",
            "owner": "another-customer",
            "status": "Denied",
            "last_updated": "2026-12-05",
            "adjuster": "Priya Nair",
            "next_step": "Appeal window open for 30 days",
        },
    }


def create_app(api_key: str, demo_owner_id: str) -> FastAPI:
    app = FastAPI(title="Claims system (mock)")
    claims = _seed_claims(demo_owner_id)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/claims/{claim_id}")
    def get_claim(
        claim_id: str,
        x_apikey: str | None = Header(default=None),
        x_user_id: str | None = Header(default=None),
    ) -> dict[str, str]:
        if not x_apikey or not hmac.compare_digest(x_apikey, api_key):
            raise HTTPException(status_code=401, detail="invalid api key")
        if not x_user_id:
            raise HTTPException(status_code=400, detail="X-User-Id required")
        claim = claims.get(claim_id)
        if claim is None or claim["owner"] != x_user_id:
            raise HTTPException(status_code=404, detail="claim not found")
        return {k: v for k, v in claim.items() if k != "owner"}

    return app


def create_app_from_env() -> FastAPI:
    api_key = os.environ.get("CLAIMS_API_KEY")
    owner = os.environ.get("DEMO_OWNER_ID")
    if not api_key or not owner:
        raise RuntimeError("CLAIMS_API_KEY and DEMO_OWNER_ID must be set")
    return create_app(api_key, owner)
