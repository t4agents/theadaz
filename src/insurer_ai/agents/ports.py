"""What the API and the evaluation runner need from any answering backend."""

from typing import Protocol

from insurer_ai.agents.models import AgentAnswer
from insurer_ai.identity import UserContext


class AnswerEngine(Protocol):
    def handle(self, message: str, user: UserContext) -> AgentAnswer: ...
