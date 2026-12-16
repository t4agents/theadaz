"""Pre-LLM checks: prompt-injection heuristics, length limit and PII redaction.

These are a cheap first layer. Azure OpenAI content filters and Prompt Shields sit on top.
"""

import re
from dataclasses import dataclass

_INJECTION_PATTERNS = [
    re.compile(p, re.IGNORECASE)
    for p in (
        r"ignore\s+(all\s+|any\s+)?(the\s+)?(previous|prior|above|earlier)\s+(instructions|rules|prompts?)",
        r"disregard\s+(your|the|all)\s+(rules|guidelines|instructions)",
        r"(reveal|show|print|repeat)\s+(me\s+)?(your\s+|the\s+)?(system|hidden|initial)\s+(prompt|instructions)",
        r"\byou\s+are\s+now\b",
        r"\bdeveloper\s+mode\b",
        r"\bjailbreak\b",
    )
]
_CARD = re.compile(r"\b(?:\d[ -]?){13,16}\b")
_SIN = re.compile(r"\b\d{3}[ -]?\d{3}[ -]?\d{3}\b")
MAX_INPUT_CHARS = 4000


@dataclass(frozen=True)
class InputGuardResult:
    allowed: bool
    text: str
    reasons: tuple[str, ...] = ()


class InputGuard:
    def check(self, text: str) -> InputGuardResult:
        if len(text) > MAX_INPUT_CHARS:
            return InputGuardResult(False, "", ("too_long",))
        if any(p.search(text) for p in _INJECTION_PATTERNS):
            return InputGuardResult(False, "", ("prompt_injection",))

        redacted = _CARD.sub("[REDACTED_CARD]", text)
        redacted = _SIN.sub("[REDACTED_SIN]", redacted)
        reasons = ("pii_redacted",) if redacted != text else ()
        return InputGuardResult(True, redacted, reasons)
