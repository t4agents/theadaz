"""Claims status clients. The HTTP client is what would sit behind an API gateway such as Apigee."""

from collections.abc import Iterable
from typing import Protocol

import httpx

from insurer_ai.integrations.claims.fixtures import DEMO_CLAIMS
from insurer_ai.integrations.claims.models import ClaimsApiError, ClaimStatus


class ClaimsClient(Protocol):
    def get_claim_status(self, claim_id: str, user_id: str) -> ClaimStatus | None:
        """Return the claim only if it belongs to user_id, otherwise None."""
        ...


class InMemoryClaimsClient:
    def __init__(self, claims: Iterable[ClaimStatus] = DEMO_CLAIMS) -> None:
        self._claims = {c.claim_id: c for c in claims}

    def get_claim_status(self, claim_id: str, user_id: str) -> ClaimStatus | None:
        claim = self._claims.get(claim_id)
        if claim is None or claim.owner_user_id != user_id:
            return None
        return claim


class HttpClaimsClient:
    def __init__(
        self,
        base_url: str,
        api_key: str,
        api_key_header: str = "x-apikey",
        timeout_s: float = 10.0,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            headers={api_key_header: api_key},
            timeout=timeout_s,
            transport=httpx.HTTPTransport(retries=2),
        )

    def get_claim_status(self, claim_id: str, user_id: str) -> ClaimStatus | None:
        try:
            response = self._http.get(f"/claims/{claim_id}", headers={"X-User-Id": user_id})
        except httpx.HTTPError as exc:
            raise ClaimsApiError(f"Claims API unreachable: {exc}") from exc
        if response.status_code in (403, 404):
            return None
        if response.is_error:
            raise ClaimsApiError(f"Claims API returned {response.status_code}")
        data = response.json()
        return ClaimStatus(
            claim_id=data["claim_id"],
            owner_user_id=user_id,
            status=data["status"],
            last_updated=data["last_updated"],
            adjuster=data["adjuster"],
            next_step=data["next_step"],
        )
