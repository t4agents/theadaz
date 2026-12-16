import time

import jwt
import pytest

from insurer_ai.foundry.entitlements import (
    ALGORITHM,
    AUDIENCE,
    ISSUER,
    EntitlementSigner,
    EntitlementVerifier,
    extract_token,
    to_message_text,
)
from insurer_ai.foundry.envelope import AnswerMeta, attach_meta, split_meta
from insurer_ai.foundry.errors import EntitlementError
from insurer_ai.identity import UserContext

SECRET = "s" * 40
USER = UserContext("oid-1", frozenset({"underwriters"}))


def test_round_trip_preserves_user_and_groups():
    token = EntitlementSigner(SECRET).issue(USER)
    assert EntitlementVerifier(SECRET).verify(token) == USER


def test_wrong_secret_is_rejected():
    token = EntitlementSigner(SECRET).issue(USER)
    with pytest.raises(EntitlementError):
        EntitlementVerifier("x" * 40).verify(token)


def test_expired_token_is_rejected():
    token = EntitlementSigner(SECRET, ttl_seconds=-60).issue(USER)
    with pytest.raises(EntitlementError):
        EntitlementVerifier(SECRET).verify(token)


def test_tampered_groups_are_rejected():
    token = EntitlementSigner(SECRET).issue(UserContext("oid-1"))
    header, _, signature = token.split(".")
    forged = jwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "sub": "oid-1", "groups": ["underwriters"],
         "iat": int(time.time()), "exp": int(time.time()) + 60},
        "other-secret-other-secret-other-secret", algorithm=ALGORITHM,
    )
    assert forged.split(".")[0] == header
    with pytest.raises(EntitlementError):
        EntitlementVerifier(SECRET).verify(forged)
    payload = forged.split(".")[1]
    with pytest.raises(EntitlementError):
        EntitlementVerifier(SECRET).verify(f"{header}.{payload}.{signature}")


def test_unsigned_token_is_rejected():
    token = jwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "sub": "oid-1", "groups": ["underwriters"],
         "iat": int(time.time()), "exp": int(time.time()) + 60},
        key=None, algorithm="none",
    )
    with pytest.raises(EntitlementError):
        EntitlementVerifier(SECRET).verify(token)


def test_group_outside_safe_alphabet_is_rejected():
    token = jwt.encode(
        {"iss": ISSUER, "aud": AUDIENCE, "sub": "oid-1", "groups": ["a') or true or ('"],
         "iat": int(time.time()), "exp": int(time.time()) + 60},
        SECRET, algorithm=ALGORITHM,
    )
    with pytest.raises(EntitlementError):
        EntitlementVerifier(SECRET).verify(token)


def test_short_secret_is_refused():
    with pytest.raises(ValueError):
        EntitlementSigner("short")
    with pytest.raises(ValueError):
        EntitlementVerifier("short")


def test_marker_helpers():
    assert extract_token(to_message_text("abc")) == "abc"
    assert extract_token("hello") is None


def test_meta_envelope_round_trip_even_with_comment_terminator_in_title():
    meta = AnswerMeta(
        route="policy_qa",
        citations=({"chunk_id": "c-1", "doc_id": "d", "title": "A --> B", "source_url": "u"},),
        trace=("route:policy_qa",),
    )
    text = attach_meta("The answer [c-1]", meta)
    assert "A --> B" not in text
    answer, parsed = split_meta(text)
    assert answer == "The answer [c-1]"
    assert parsed == meta


def test_split_meta_without_envelope_returns_text():
    assert split_meta("plain answer") == ("plain answer", None)
