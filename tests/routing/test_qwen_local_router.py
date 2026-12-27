import asyncio
import json

import httpx
import pytest

from persian_gold_and_currency_assistant.routing.contracts import (
    ConversationMessage,
    Route,
    RoutingDecision,
    RoutingInput,
)
from persian_gold_and_currency_assistant.routing.errors import (
    RouterConnectionError,
    RouterResponseError,
    RouterServiceError,
)
from persian_gold_and_currency_assistant.routing.qwen_local import (
    QwenLocalRouter,
)


def create_routing_input() -> RoutingInput:
    return RoutingInput(
        message="قیمت طلای ۱۸ عیار چقدر است؟",
        conversation_history=(
            ConversationMessage(
                role="user",
                content="می‌خواهم قیمت طلا را بدانم.",
            ),
        ),
    )


def create_router(response_content: str) -> QwenLocalRouter:
    def mock_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=200,
            json={
                "message": {
                    "content": response_content,
                },
                "done": True,
            },
        )

    transport = httpx.MockTransport(mock_ollama)
    return QwenLocalRouter(transport=transport)


def test_classify_returns_valid_routing_decision():
    def mock_ollama(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)

        assert request.method == "POST"
        assert request.url.path == "/api/chat"

        assert payload["model"] == "qwen3-4b-local"
        assert payload["stream"] is False
        assert payload["think"] is False

        assert payload["options"]["temperature"] == 0
        assert payload["options"]["num_predict"] == 24

        schema = payload["format"]

        assert schema["type"] == "object"
        assert schema["required"] == ["route"]
        assert schema["additionalProperties"] is False

        allowed_routes = schema["properties"]["route"]["enum"]

        assert set(allowed_routes) == {
            route.value for route in Route
        }

        assert len(payload["messages"]) == 2
        assert payload["messages"][0]["role"] == "system"
        assert payload["messages"][1]["role"] == "user"

        return httpx.Response(
            status_code=200,
            json={
                "message": {
                    "content": json.dumps(
                        {"route": "quote"}
                    ),
                },
                "done": True,
            },
        )

    transport = httpx.MockTransport(mock_ollama)
    router = QwenLocalRouter(transport=transport)

    decision = asyncio.run(
        router.classify(create_routing_input())
    )

    assert isinstance(decision, RoutingDecision)
    assert decision.route == Route.QUOTE
    assert decision.provider == "qwen"
    assert decision.confidence is None
    assert decision.reason is None


@pytest.mark.parametrize("route", list(Route))
def test_classify_accepts_all_supported_routes(route):
    router = create_router(
        json.dumps({"route": route.value})
    )

    decision = asyncio.run(
        router.classify(create_routing_input())
    )

    assert decision.route == route


def test_classify_raises_connection_error():
    def mock_ollama(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(
            "Connection failed",
            request=request,
        )

    transport = httpx.MockTransport(mock_ollama)
    router = QwenLocalRouter(transport=transport)

    with pytest.raises(RouterConnectionError):
        asyncio.run(router.classify(create_routing_input()))


def test_classify_raises_service_error():
    def mock_ollama(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            status_code=503,
            json={"error": "Service unavailable"},
        )

    transport = httpx.MockTransport(mock_ollama)
    router = QwenLocalRouter(transport=transport)

    with pytest.raises(RouterServiceError) as exc_info:
        asyncio.run(router.classify(create_routing_input()))

    assert exc_info.value.status_code == 503


def test_classify_raises_response_error_for_invalid_json():
    router = create_router("This is not valid JSON")

    with pytest.raises(RouterResponseError):
        asyncio.run(router.classify(create_routing_input()))


def test_classify_rejects_unknown_route():
    router = create_router(
        json.dumps({"route": "weather"})
    )

    with pytest.raises(RouterResponseError):
        asyncio.run(router.classify(create_routing_input()))


def test_classify_rejects_non_string_route():
    router = create_router(
        json.dumps({"route": 123})
    )

    with pytest.raises(RouterResponseError):
        asyncio.run(router.classify(create_routing_input()))


def test_classify_rejects_unexpected_fields():
    router = create_router(
        json.dumps(
            {
                "route": "quote",
                "confidence": 0.95,
            }
        )
    )

    with pytest.raises(RouterResponseError):
        asyncio.run(router.classify(create_routing_input()))