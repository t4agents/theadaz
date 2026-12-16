"""In-band metadata carried with the answer text (route, citations, trace).

Hosted agents answer over the Responses protocol, which only guarantees text output. The agent
appends one HTML comment with a JSON document; the BFF strips it and turns it into the structured
API response. Rendered as markdown by any other client, the comment is invisible.
"""

import json
import re
from dataclasses import dataclass, field
from typing import Any

_PREFIX = "<!--insurer-meta:"
_SUFFIX = "-->"
_PATTERN = re.compile(r"\s*<!--insurer-meta:(.*?)-->\s*$", re.DOTALL)


@dataclass(frozen=True)
class AnswerMeta:
    route: str | None = None
    blocked: bool = False
    citations: tuple[dict[str, str], ...] = ()
    contexts: tuple[dict[str, Any], ...] = ()  # passages the agent was given; used by evaluations
    trace: tuple[str, ...] = field(default_factory=tuple)

    def to_dict(self) -> dict[str, Any]:
        return {
            "route": self.route,
            "blocked": self.blocked,
            "citations": list(self.citations),
            "contexts": list(self.contexts),
            "trace": list(self.trace),
        }


def attach_meta(answer: str, meta: AnswerMeta) -> str:
    # ">" keeps a literal "-->" inside a title from closing the comment early.
    payload = json.dumps(meta.to_dict(), ensure_ascii=True).replace(">", "\\u003e")
    return f"{answer}\n\n{_PREFIX}{payload}{_SUFFIX}"


def split_meta(text: str) -> tuple[str, AnswerMeta | None]:
    match = _PATTERN.search(text)
    if match is None:
        return text.strip(), None
    answer = text[: match.start()].strip()
    try:
        raw = json.loads(match.group(1))
        citations = tuple(
            {k: str(c.get(k, "")) for k in ("chunk_id", "doc_id", "title", "source_url")}
            for c in raw.get("citations", [])
        )
        meta = AnswerMeta(
            route=raw.get("route"),
            blocked=bool(raw.get("blocked", False)),
            citations=citations,
            contexts=tuple(dict(c) for c in raw.get("contexts", [])),
            trace=tuple(str(t) for t in raw.get("trace", [])),
        )
    except (ValueError, AttributeError, TypeError):
        return answer, None
    return answer, meta
