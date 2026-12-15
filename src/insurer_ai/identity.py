"""Caller identity shared by the API, agents and retrieval layers."""

import re
from dataclasses import dataclass

GROUP_PATTERN = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
PUBLIC_GROUP = "public"


def validate_group(group: str) -> str:
    """Group names end up inside a search filter, so only a safe alphabet is allowed."""
    if not GROUP_PATTERN.match(group):
        raise ValueError(f"Invalid group name: {group!r}")
    return group


@dataclass(frozen=True)
class UserContext:
    user_id: str
    groups: frozenset[str] = frozenset()

    def effective_groups(self) -> frozenset[str]:
        """Every caller implicitly belongs to the public group."""
        return frozenset(validate_group(g) for g in self.groups) | {PUBLIC_GROUP}
