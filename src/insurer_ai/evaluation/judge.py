"""LLM-as-judge for groundedness and relevance."""

import json
from collections.abc import Sequence
from importlib import resources

from insurer_ai.agents.llm import ChatModel
from insurer_ai.evaluation.models import JudgeScores
from insurer_ai.retrieval.models import RetrievedChunk


def _load_judge_prompt() -> str:
    return (
        resources.files("insurer_ai.evaluation.prompts")
        .joinpath("judge.md")
        .read_text(encoding="utf-8")
        .strip()
    )


class LLMJudge:
    def __init__(self, model: ChatModel) -> None:
        self._model = model
        self._prompt = _load_judge_prompt()

    def score(self, question: str, answer: str, contexts: Sequence[RetrievedChunk]) -> JudgeScores:
        context_text = "\n\n".join(f"[{c.chunk_id}] {c.content}" for c in contexts)
        reply = self._model.complete(
            [
                {"role": "system", "content": self._prompt},
                {
                    "role": "user",
                    "content": f"QUESTION:\n{question}\n\nCONTEXT:\n{context_text}\n\nANSWER:\n{answer}",
                },
            ],
            json_mode=True,
        )
        try:
            data = json.loads(reply.content or "")
            return JudgeScores(
                groundedness=int(data["groundedness"]),
                relevance=int(data["relevance"]),
                rationale=str(data.get("rationale", "")),
            )
        except (json.JSONDecodeError, KeyError, ValueError, TypeError):
            return JudgeScores(groundedness=1, relevance=1, rationale="judge output unparseable")
