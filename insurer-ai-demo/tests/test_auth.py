import time
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from insurer_ai.api.dependencies import get_user
from insurer_ai.auth.entra import EntraTokenValidator
from insurer_ai.auth.errors import AuthError
from insurer_ai.config.loader import get_settings
from insurer_ai.config.settings import Settings
from insurer_ai.identity import UserContext

TENANT = "11111111-1111-1111-1111-111111111111"
CLIENT = "22222222-2222-2222-2222-222222222222"
KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)


class FakeJwks:
    def get_signing_key_from_jwt(self, token: str):
        return SimpleNamespace(key=KEY.public_key())


def make_token(**overrides) -> str:
    claims = {
        "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
        "aud": CLIENT,
        "exp": int(time.time()) + 600,
        "scp": "access_as_user",
        "oid": "user-oid-1",
        "roles": ["underwriters"],
    }
    claims.update(overrides)
    return jwt.encode({k: v for k, v in claims.items() if v is not None}, KEY, algorithm="RS256")


def validator() -> EntraTokenValidator:
    return EntraTokenValidator(TENANT, CLIENT, jwks_client=FakeJwks())


def test_valid_token_yields_user_with_roles_as_groups():
    user = validator().validate(make_token())
    assert user == UserContext("user-oid-1", frozenset({"underwriters"}))


def test_v1_style_issuer_and_api_uri_audience_are_accepted():
    token = make_token(iss=f"https://sts.windows.net/{TENANT}/", aud=f"api://{CLIENT}")
    assert validator().validate(token).user_id == "user-oid-1"


def test_user_without_roles_gets_no_groups():
    assert validator().validate(make_token(roles=None)).groups == frozenset()


def test_unsafe_role_values_are_dropped():
    token = make_token(roles=["underwriters", "x') or true or ('y"])
    assert validator().validate(token).groups == frozenset({"underwriters"})


@pytest.mark.parametrize(
    "overrides",
    [
        {"aud": "someone-else"},
        {"iss": "https://evil.example/"},
        {"exp": int(time.time()) - 3600},
        {"scp": "other_scope"},
        {"scp": None},
        {"oid": None, "sub": None},
    ],
)
def test_bad_tokens_are_rejected(overrides):
    with pytest.raises(AuthError):
        validator().validate(make_token(**overrides))


def test_token_signed_with_a_different_key_is_rejected():
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    forged = jwt.encode(
        {
            "iss": f"https://login.microsoftonline.com/{TENANT}/v2.0",
            "aud": CLIENT,
            "exp": int(time.time()) + 600,
            "scp": "access_as_user",
            "oid": "attacker",
            "roles": ["underwriters"],
        },
        other,
        algorithm="RS256",
    )
    with pytest.raises(AuthError):
        validator().validate(forged)


def _client(settings: Settings) -> TestClient:
    app = FastAPI()

    @app.get("/whoami")
    def whoami(user: UserContext = Depends(get_user)) -> dict:
        return {"user_id": user.user_id, "groups": sorted(user.groups)}

    app.dependency_overrides[get_settings] = lambda: settings
    return TestClient(app)


def _settings(**kwargs) -> Settings:
    return Settings(azure_openai_endpoint="https://x", azure_search_endpoint="https://y", **kwargs)


def test_entra_mode_rejects_missing_token_and_ignores_dev_headers():
    client = _client(_settings(auth_mode="entra", entra_tenant_id=TENANT, entra_api_client_id=CLIENT))
    response = client.get("/whoami", headers={"X-User-Id": "attacker", "X-User-Groups": "underwriters"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_entra_mode_rejects_garbage_bearer_token():
    client = _client(_settings(auth_mode="entra", entra_tenant_id=TENANT, entra_api_client_id=CLIENT))
    assert client.get("/whoami", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_entra_mode_without_configuration_fails_closed():
    client = _client(_settings(auth_mode="entra"))
    assert client.get("/whoami", headers={"Authorization": "Bearer x"}).status_code == 500


def test_dev_mode_uses_headers_and_validates_groups():
    client = _client(_settings(auth_mode="dev"))
    ok = client.get("/whoami", headers={"X-User-Id": "u1", "X-User-Groups": "adjusters"})
    assert ok.json() == {"user_id": "u1", "groups": ["adjusters"]}
    assert client.get("/whoami").status_code == 400
    assert client.get("/whoami", headers={"X-User-Id": "u", "X-User-Groups": "a'b"}).status_code == 400
