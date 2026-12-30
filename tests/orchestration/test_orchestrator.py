
from unittest.mock import AsyncMock

import pytest

from persian_gold_and_currency_assistant.orchestration.contracts import (
    AssistantResponse,
)
from persian_gold_and_currency_assistant.orchestration.orchestrator import (
    Orchestrator,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
)


class FakeRouter:
    def __init__(self, route: Route) -> None:
        self.route = route
        self.classify = AsyncMock(
            return_value=RoutingDecision(
                route=route,
                provider="test",
                confidence=1.0,
            )
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("route", "expected_status", "handler_name"),
    [
        (Route.QUOTE, "success", "quote"),
        (Route.CALCULATION, "success", "calculation"),
        (Route.RAG, "success", "rag"),
    ],
)
async def test_orchestrator_dispatches_to_handler(
    route: Route,
    expected_status: str,
    handler_name: str,
) -> None:
    router = FakeRouter(route)

    quote_handler = AsyncMock()
    calculation_handler = AsyncMock()
    rag_handler = AsyncMock()

    handlers = {
        "quote": quote_handler,
        "calculation": calculation_handler,
        "rag": rag_handler,
    }

    handlers[handler_name].handle.return_value = {
        "message": "Test response",
        "data": {"status": expected_status},
    }

    orchestrator = Orchestrator(
        router=router,
        quote_handler=quote_handler,
        calculation_handler=calculation_handler,
        rag_handler=rag_handler,
    )

    response = await orchestrator.handle("test message")

    assert isinstance(response, AssistantResponse)
    assert response.message == "Test response"
    assert response.data == {"status": expected_status}
    assert response.routing_decision.route == route

    handlers[handler_name].handle.assert_awaited_once_with(
        "test message"
    )

    for name, handler in handlers.items():
        if name != handler_name:
            handler.handle.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("route", "expected_status"),
    [
        (Route.CLARIFICATION, "clarification_required"),
        (Route.DIVAR_SEARCH, "not_configured"),
        (Route.OUT_OF_SCOPE, "out_of_scope"),
    ],
)
async def test_orchestrator_handles_non_handler_routes(
    route: Route,
    expected_status: str,
) -> None:
    router = FakeRouter(route)

    quote_handler = AsyncMock()
    calculation_handler = AsyncMock()
    rag_handler = AsyncMock()

    orchestrator = Orchestrator(
        router=router,
        quote_handler=quote_handler,
        calculation_handler=calculation_handler,
        rag_handler=rag_handler,
    )

    response = await orchestrator.handle("test message")

    assert response.routing_decision.route == route
    assert response.data["status"] == expected_status

    quote_handler.handle.assert_not_awaited()
    calculation_handler.handle.assert_not_awaited()
    rag_handler.handle.assert_not_awaited()


@pytest.mark.asyncio
async def test_orchestrator_handles_unconfigured_rag() -> None:
    router = FakeRouter(Route.RAG)

    orchestrator = Orchestrator(
        router=router,
        quote_handler=AsyncMock(),
        calculation_handler=AsyncMock(),
        rag_handler=None,
    )

    response = await orchestrator.handle("test message")

    assert response.data == {
        "status": "not_configured",
        "route": Route.RAG.value,
    }


@pytest.mark.asyncio
async def test_orchestrator_passes_conversation_history_to_router() -> None:
    from persian_gold_and_currency_assistant.routing.contracts import (
        ConversationMessage,
    )

    router = FakeRouter(Route.CLARIFICATION)

    history = (
        ConversationMessage(
            role="user",
            content="قیمت طلا چقدر است؟",
        ),
        ConversationMessage(
            role="assistant",
            content="طلای ۱۸ عیار؟",
        ),
    )

    orchestrator = Orchestrator(
        router=router,
        quote_handler=AsyncMock(),
        calculation_handler=AsyncMock(),
    )

    await orchestrator.handle(
        "بله",
        conversation_history=history,
    )

    routing_input = router.classify.await_args.args[0]

    assert routing_input.message == "بله"
    assert routing_input.conversation_history == history
