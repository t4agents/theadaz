import httpx
import pytest

from insurer_ai.integrations.claims.client import HttpClaimsClient, InMemoryClaimsClient
from insurer_ai.integrations.claims.models import ClaimsApiError


def test_in_memory_client_returns_own_claim():
    claim = InMemoryClaimsClient().get_claim_status("CLM-1001", "demo-user")
    assert claim is not None and claim.status == "In review"


def test_in_memory_client_hides_other_users_claim():
    assert InMemoryClaimsClient().get_claim_status("CLM-2001", "demo-user") is None


def test_public_dict_never_exposes_owner():
    claim = InMemoryClaimsClient().get_claim_status("CLM-1001", "demo-user")
    assert "owner_user_id" not in claim.to_public_dict()


def _http_client(handler) -> HttpClaimsClient:
    client = HttpClaimsClient("https://gateway.test", "secret")
    client._http = httpx.Client(
        base_url="https://gateway.test",
        headers={"x-apikey": "secret"},
        transport=httpx.MockTransport(handler),
    )
    return client


def test_http_client_maps_response_and_sends_identity_headers():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["path"] = request.url.path
        seen["user"] = request.headers["x-user-id"]
        seen["key"] = request.headers["x-apikey"]
        return httpx.Response(
            200,
            json={
                "claim_id": "CLM-1001",
                "status": "In review",
                "last_updated": "2026-12-10",
                "adjuster": "Jordan Lee",
                "next_step": "Waiting",
            },
        )

    claim = _http_client(handler).get_claim_status("CLM-1001", "demo-user")

    assert claim.status == "In review"
    assert seen == {"path": "/claims/CLM-1001", "user": "demo-user", "key": "secret"}


def test_http_client_treats_404_and_403_as_not_found():
    for status in (403, 404):
        client = _http_client(lambda request, s=status: httpx.Response(s))
        assert client.get_claim_status("CLM-1", "u") is None


def test_http_client_raises_on_server_error():
    with pytest.raises(ClaimsApiError):
        _http_client(lambda request: httpx.Response(500)).get_claim_status("CLM-1001", "u")
