from fastapi import APIRouter, Depends, HTTPException

from persian_gold_and_currency_assistant.api.dependencies import (
    get_orchestrator,
)
from persian_gold_and_currency_assistant.api.schemas.chat import (
    ChatRequest,
    ChatResponse,
    RoutingDecisionSchema,
)
from persian_gold_and_currency_assistant.orchestration.orchestrator import (
    Orchestrator,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    ConversationMessage,
)
from persian_gold_and_currency_assistant.routing.errors import (
    RouterError,
)


router = APIRouter(
    prefix="/api/v1/chat",
    tags=["Chat"],
)


@router.post("", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    orchestrator: Orchestrator = Depends(get_orchestrator),
) -> ChatResponse:
    """Process a user message through the assistant orchestrator."""

    history = tuple(
        ConversationMessage(
            role=item.role,
            content=item.content,
        )
        for item in payload.conversation_history
    )

    try:
        response = await orchestrator.handle(
            message=payload.message,
            conversation_history=history,
        )

    except RouterError as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Routing service unavailable: {exc}",
        ) from exc

    return ChatResponse(
        message=response.message,
        routing_decision=RoutingDecisionSchema(
            route=response.routing_decision.route,
            provider=response.routing_decision.provider,
            confidence=response.routing_decision.confidence,
            reason=response.routing_decision.reason,
        ),
        data=response.data,
    )