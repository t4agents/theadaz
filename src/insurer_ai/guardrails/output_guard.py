"""Post-LLM groundedness gate: an answer must cite at least one passage it was actually given."""

import re
from collections.abc import Sequence
from dataclasses import dataclass

from insurer_ai.guardrails.messages import NOT_FOUND_MESSAGE
from insurer_ai.retrieval.models import RetrievedChunk

_CITATION = re.compile(r"\[([A-Za-z0-9_=\-]+)\]")


@dataclass(frozen=True)
class GroundingResult:
    allowed: bool
    text: str
    cited_chunks: tuple[RetrievedChunk, ...] = ()
    reasons: tuple[str, ...] = ()


class OutputGuard:
    def check(self, text: str, contexts: Sequence[RetrievedChunk]) -> GroundingResult:
        if NOT_FOUND_MESSAGE in text:
            return GroundingResult(True, NOT_FOUND_MESSAGE)

        by_id = {c.chunk_id: c for c in contexts}
        cited_ids = _CITATION.findall(text)
        valid = [cid for cid in dict.fromkeys(cited_ids) if cid in by_id]
        if not valid:
            reason = "no_citation" if not cited_ids else "unknown_citation"
            return GroundingResult(False, NOT_FOUND_MESSAGE, reasons=(reason,))

        # Drop markers that point at chunks the model never saw (fabricated citations).
        cleaned = _CITATION.sub(lambda m: m.group(0) if m.group(1) in by_id else "", text)
        return GroundingResult(True, cleaned, tuple(by_id[cid] for cid in valid))
