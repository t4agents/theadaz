"""Contract tests: the AI service's HttpClaimsClient against the standalone claims mock."""

from fastapi.testclient import TestClient

from insurer_ai.integrations.claims.client import HttpClaimsClient
from services.claims_mock.main import create_app

KEY = "gateway-key"
OWNER = "oid-of-demo-user"


def _client() -> TestClient:
    return TestClient(create_app(KEY, OWNER), base_url="http://claims.test", headers={"x-apikey": KEY})


def test_http_claims_client_works_against_the_mock_service():
    client = HttpClaimsClient("http://claims.test", KEY)
    client._http = _client()

    own = client.get_claim_status("CLM-1001", OWNER)
    assert own is not None and own.status == "In review"
    assert client.get_claim_status("CLM-2001", OWNER) is None  # belongs to someone else
    assert client.get_claim_status("CLM-1001", "stranger") is None  # not the owner
    assert client.get_claim_status("CLM-9999", OWNER) is None


def test_mock_rejects_missing_or_wrong_api_key():
    app = create_app(KEY, OWNER)
    anonymous = TestClient(app, base_url="http://claims.test")
    assert anonymous.get("/claims/CLM-1001", headers={"X-User-Id": OWNER}).status_code == 401
    wrong = TestClient(app, base_url="http://claims.test", headers={"x-apikey": "nope"})
    assert wrong.get("/claims/CLM-1001", headers={"X-User-Id": OWNER}).status_code == 401


def test_mock_never_returns_the_owner_field():
    response = _client().get("/claims/CLM-1001", headers={"X-User-Id": OWNER})
    assert response.status_code == 200
    assert "owner" not in response.json()
