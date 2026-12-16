"""Short-lived signed user entitlements.

The Foundry platform tells a hosted agent *which stable user id* is calling, but not that
user's group memberships. The BFF has already validated the user's Entra token and derived the
groups, so it signs them (HS256, 2 minutes) and the agent verifies the signature before any
retrieval filter is built. A caller that can invoke the agent but does not hold the signing key
cannot grant itself groups.
"""

import time

import jwt

from insurer_ai.foundry.errors import EntitlementError
from insurer_ai.identity import UserContext, validate_group

ISSUER = "insurer-bff"
AUDIENCE = "insurer-agent"
ALGORITHM = "HS256"
MARKER = "INSURER_CTX:"
MIN_SECRET_CHARS = 32


def _check_secret(secret: str) -> str:
    if len(secret) < MIN_SECRET_CHARS:
        raise ValueError(f"Entitlement secret must be at least {MIN_SECRET_CHARS} characters")
    return secret


def to_message_text(token: str) -> str:
    return f"{MARKER}{token}"


def extract_token(text: str) -> str | None:
    stripped = text.strip()
    return stripped[len(MARKER):].strip() if stripped.startswith(MARKER) else None


class EntitlementSigner:
    def __init__(self, secret: str, ttl_seconds: int = 120) -> None:
        self._secret = _check_secret(secret)
        self._ttl = ttl_seconds

    def issue(self, user: UserContext) -> str:
        now = int(time.time())
        claims = {
            "iss": ISSUER,
            "aud": AUDIENCE,
            "sub": user.user_id,
            "groups": sorted(user.groups),
            "iat": now,
            "exp": now + self._ttl,
        }
        return jwt.encode(claims, self._secret, algorithm=ALGORITHM)


class EntitlementVerifier:
    def __init__(self, secret: str) -> None:
        self._secret = _check_secret(secret)

    def verify(self, token: str) -> UserContext:
        try:
            claims = jwt.decode(
                token,
                self._secret,
                algorithms=[ALGORITHM],  # pin the algorithm: never accept "none" or RS/HS confusion
                audience=AUDIENCE,
                issuer=ISSUER,
                leeway=5,
                options={"require": ["exp", "iat", "iss", "aud", "sub"]},
            )
            subject = claims["sub"]
            groups = frozenset(validate_group(g) for g in claims.get("groups", []))
        except (jwt.PyJWTError, ValueError, TypeError) as exc:
            raise EntitlementError(str(exc)) from exc
        if not isinstance(subject, str) or not subject:
            raise EntitlementError("empty subject")
        return UserContext(user_id=subject, groups=groups)
