import json

from insurer_ai.agents.llm import ChatModel
from insurer_ai.agents.models import Route


class RouterAgent:
    def __init__(self, model: ChatModel, system_prompt: str) -> None:
        self._model = model
        self._system_prompt = system_prompt

    def classify(self, message: str) -> Route:
        reply = self._model.complete(
            [
                {"role": "system", "content": self._system_prompt},
                {"role": "user", "content": message},
            ],
            json_mode=True,
        )
        try:
            return Route(json.loads(reply.content or "")["route"])
        except (json.JSONDecodeError, KeyError, ValueError, TypeError):
            return Route.OUT_OF_SCOPE  # fail closed
