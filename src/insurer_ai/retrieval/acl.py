"""Security trimming: translate the caller's groups into an OData filter."""

from insurer_ai.identity import UserContext
from insurer_ai.retrieval.index_schema import Fields


def build_acl_filter(user: UserContext) -> str:
    # effective_groups() validates every group name, so nothing can break out of the quotes.
    groups = ",".join(sorted(user.effective_groups()))
    return f"{Fields.ALLOWED_GROUPS}/any(g: search.in(g, '{groups}', ','))"
