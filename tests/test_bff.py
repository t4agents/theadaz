import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from services.bff.main import BffSettings, create_app

TENANT = "11111111-1111-1111-1111-111111111111"
CLIENT = "22222222-2222-2222-2222-222222222222"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
FAKE_RESPONSE = {
    "answer": "This is a temporary hard-coded BFF response. Agent integration is the next step.",
    "route": None,
    "blocked": False,
    "citations": [],
    "trace": ["bff:stub"],
}


class FakeJwks:
    def get_signing_key_from_jwt(self, token: str):
        return SimpleNamespace(key=KEY.public_key())


def token(**overrides) -> str:
    claims = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "aud": CLIENT,
        "exp": int(time.time()) + 600,
        "scp": "access_as_user",
        "oid": "user-oid-1",
        "roles": ["underwriters"],
    }
    claims.update(overrides)
    return jwt.encode(claims, KEY, algorithm="RS256")


def settings() -> BffSettings:
    return BffSettings(
        entra_tenant_id=TENANT,
        entra_api_client_id=CLIENT,
        cors_allowed_origins=("https://frontend.example",),
    )


def test_health_endpoint_is_available():
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        assert client.get("/healthz").json() == {"status": "ok"}


def test_frontend_origin_is_allowed_for_preflight_requests():
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        response = client.options(
            "/chat",
            headers={
                "Origin": "https://frontend.example",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://frontend.example"


def test_chat_requires_a_valid_entra_access_token():
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        response = client.post("/chat", json={"message": "Hello"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_chat_rejects_access_token_without_api_scope():
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"message": "Hello"},
            headers={"Authorization": f"Bearer {token(scp='other_scope')}"},
        )
    assert response.status_code == 401


@pytest.mark.parametrize(
    "claims",
    [
        {"aud": "another-api"},
        {"iss": "https://issuer.example"},
        {"exp": int(time.time()) - 600},
    ],
)
def test_chat_rejects_invalid_access_token_claims(claims):
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"message": "Hello"},
            headers={"Authorization": f"Bearer {token(**claims)}"},
        )
    assert response.status_code == 401


def test_chat_returns_the_hardcoded_fake_response_for_authenticated_user():
    app = create_app(settings(), jwks_client=FakeJwks())
    with TestClient(app) as client:
        response = client.post(
            "/chat",
            json={"message": "What is my deductible?"},
            headers={"Authorization": f"Bearer {token()}"},
        )

    assert response.status_code == 200
    assert response.json() == FAKE_RESPONSE
