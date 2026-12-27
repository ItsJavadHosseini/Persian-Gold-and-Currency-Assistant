
from dataclasses import dataclass, field

from persian_gold_and_currency_assistant.routing.contracts import (
    RoutingDecision,
)


@dataclass(frozen=True, slots=True)
class HandlerResult:
    """Result produced by a route handler."""

    message: str
    data: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Handler message cannot be empty.")

        if not isinstance(self.data, dict):
            raise TypeError("Handler data must be a dictionary.")


@dataclass(frozen=True, slots=True)
class AssistantResponse:
    """Final response returned by the orchestrator."""

    message: str
    routing_decision: RoutingDecision
    data: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Assistant message cannot be empty.")

        if not isinstance(self.routing_decision, RoutingDecision):
            raise TypeError("Invalid routing decision.")

        if not isinstance(self.data, dict):
            raise TypeError("Assistant response data must be a dictionary.")
