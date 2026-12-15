"""Validates Microsoft Entra ID access tokens and turns them into a UserContext.

- Signature: RS256 against the tenant's published signing keys (JWKS, cached by PyJWKClient).
- Audience / issuer: accepts both v1 and v2 token shapes, so the app registration's
  token-version setting does not matter.
- Authorisation data: the `roles` claim (app roles assigned to the user) becomes the user's
  groups for retrieval security trimming. App roles avoid the "groups overage" problem.
"""

from typing import Any, Protocol

import jwt

from insurer_ai.auth.errors import AuthError
from insurer_ai.identity import GROUP_PATTERN, UserContext


class SigningKeyProvider(Protocol):
    def get_signing_key_from_jwt(self, token: str) -> Any: ...


class EntraTokenValidator:
    def __init__(
        self,
        tenant_id: str,
        api_client_id: str,
        required_scope: str = "access_as_user",
        jwks_client: SigningKeyProvider | None = None,
    ) -> None:
        self._audiences = [api_client_id, f"api://{api_client_id}"]
        self._issuers = [
            f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            f"https://sts.windows.net/{tenant_id}/",
        ]
        self._required_scope = required_scope
        self._jwks = jwks_client or jwt.PyJWKClient(
            f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
        )

    def validate(self, token: str) -> UserContext:
        try:
            signing_key = self._jwks.get_signing_key_from_jwt(token).key
            claims = jwt.decode(
                token,
                signing_key,
                algorithms=["RS256"],
                audience=self._audiences,
                issuer=self._issuers,
                leeway=60,
                options={"require": ["exp", "iss", "aud"]},
            )
        except jwt.PyJWTError as exc:
            raise AuthError(f"token rejected: {exc}") from exc

        if self._required_scope not in str(claims.get("scp", "")).split():
            raise AuthError(f"missing scope {self._required_scope}")

        user_id = claims.get("oid") or claims.get("sub")
        if not user_id:
            raise AuthError("token has no subject")

        roles = claims.get("roles") or []
        groups = frozenset(r for r in roles if isinstance(r, str) and GROUP_PATTERN.match(r))
        return UserContext(user_id=str(user_id), groups=groups)
