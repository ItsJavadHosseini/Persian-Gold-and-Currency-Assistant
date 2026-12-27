from pydantic import Field

from persian_gold_and_currency_assistant.api.schemas.market_data import (
    APIBaseModel,
)
from persian_gold_and_currency_assistant.routing.contracts import Route


class ChatMessageSchema(APIBaseModel):
    role: str
    content: str = Field(min_length=1)


class ChatRequest(APIBaseModel):
    message: str = Field(min_length=1)
    conversation_history: list[ChatMessageSchema] = Field(
        default_factory=list
    )


class RoutingDecisionSchema(APIBaseModel):
    route: Route
    provider: str
    confidence: float | None = None
    reason: str | None = None


class ChatResponse(APIBaseModel):
    message: str
    routing_decision: RoutingDecisionSchema
    data: dict[str, object] = Field(default_factory=dict)