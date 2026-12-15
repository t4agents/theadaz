import pytest

from insurer_ai.identity import UserContext
from insurer_ai.retrieval.acl import build_acl_filter


def test_filter_always_includes_public_and_sorts_groups():
    user = UserContext("u1", frozenset({"underwriters"}))
    assert build_acl_filter(user) == (
        "allowed_groups/any(g: search.in(g, 'public,underwriters', ','))"
    )


def test_user_with_no_groups_only_sees_public():
    assert "'public'" in build_acl_filter(UserContext("u1"))


def test_group_names_cannot_inject_filter_syntax():
    user = UserContext("u1", frozenset({"x') or true or search.in(g, 'y"}))
    with pytest.raises(ValueError):
        build_acl_filter(user)
