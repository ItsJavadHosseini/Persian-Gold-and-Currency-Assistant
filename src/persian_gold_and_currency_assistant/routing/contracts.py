from dataclasses import dataclass, field
from enum import Enum
from math import isfinite


class Route(str, Enum):
    """Supported routing destinations."""

    RAG = "rag"
    QUOTE = "quote"
    CALCULATION = "calculation"
    DIVAR_SEARCH = "divar_search"
    EMAIL_DRAFT = "email_draft"
    CLARIFICATION = "clarification"
    OUT_OF_SCOPE = "out_of_scope"


@dataclass(frozen=True)
class ConversationMessage:
    """A single message in the conversation history."""

    role: str
    content: str

    def __post_init__(self) -> None:
        if not isinstance(self.role, str) or not self.role.strip():
            raise ValueError("Message role cannot be empty.")

        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("Message content cannot be empty.")


@dataclass(frozen=True)
class RoutingInput:
    """Input shared by all router implementations."""

    message: str
    conversation_history: tuple[ConversationMessage, ...] = field(
        default_factory=tuple
    )

    def __post_init__(self) -> None:
        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Routing message cannot be empty.")

        if not isinstance(self.conversation_history, tuple):
            raise TypeError("Conversation history must be a tuple.")

        if not all(
            isinstance(item, ConversationMessage)
            for item in self.conversation_history
        ):
            raise TypeError(
                "Conversation history must contain ConversationMessage objects."
            )


@dataclass(frozen=True)
class RoutingDecision:
    """Structured routing decision returned by a router."""

    route: Route
    provider: str
    confidence: float | None = None
    reason: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.route, Route):
            raise TypeError("Route must be a Route enum member.")

        if not isinstance(self.provider, str) or not self.provider.strip():
            raise ValueError("Provider cannot be empty.")

        if self.confidence is not None:
            if (
                not isinstance(self.confidence, (int, float))
                or isinstance(self.confidence, bool)
                or not isfinite(self.confidence)
                or not 0.0 <= self.confidence <= 1.0
            ):
                raise ValueError(
                    "Confidence must be a finite number between 0 and 1."
                )