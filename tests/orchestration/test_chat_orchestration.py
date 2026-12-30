from fastapi.testclient import TestClient

from persian_gold_and_currency_assistant.api.main import create_app

from persian_gold_and_currency_assistant.divar.contracts import (
    DivarProviderError,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
)


class FakeRouter:
    def __init__(self, route: Route) -> None:
        self.route = route
        self.last_input = None

    async def classify(self, routing_input):
        self.last_input = routing_input

        return RoutingDecision(
            route=self.route,
            provider="test-router",
            confidence=1.0,
            reason="API orchestration integration test",
        )


class FakeVectorStore:
    """Prevent initialization of a real Qdrant instance."""


class FakeDivarProvider:
    """Fake MCP provider for API integration tests."""

    def __init__(self, connect_error=None) -> None:
        self.connect_error = connect_error
        self.connected = False
        self.closed = False
        self.last_query = None

    async def connect(self) -> None:
        if self.connect_error:
            raise self.connect_error

        self.connected = True

    async def close(self) -> None:
        self.closed = True
        self.connected = False

    async def search_ads(self, **kwargs):
        self.last_query = kwargs

        if not self.connected:
            raise DivarProviderError("Provider is not connected.")

        return {
            "items": [
                {
                    "token": "test-ad-001",
                    "title": "پراید مدل ۱۳۹۹",
                    "price_toman": 750_000_000,
                    "price_is_placeholder": False,
                    "negotiable": False,
                    "city": "تهران",
                    "district": "تهرانسر",
                    "time_ago": "۱ ساعت پیش",
                    "image_count": 2,
                    "url": "https://divar.ir/v/test-ad-001",
                }
            ],
            "returned": 1,
            "candidates": 10,
            "has_next_page": True,
        }


def test_chat_api_dispatches_through_orchestrator():
    router = FakeRouter(Route.CLARIFICATION)

    app = create_app(
        router=router,
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "بله",
                "conversation_history": [
                    {
                        "role": "user",
                        "content": "قیمت طلای ۱۸ عیار چقدر است؟",
                    },
                    {
                        "role": "assistant",
                        "content": "منظورتان قیمت هر گرم طلاست؟",
                    },
                ],
            },
        )

    assert response.status_code == 200

    data = response.json()

    assert data["routing_decision"]["route"] == "clarification"
    assert data["routing_decision"]["provider"] == "test-router"
    assert data["routing_decision"]["confidence"] == 1.0

    assert data["data"]["status"] == "clarification_required"

    assert router.last_input is not None
    assert router.last_input.message == "بله"

    assert len(router.last_input.conversation_history) == 2

    assert (
        router.last_input.conversation_history[0].content
        == "قیمت طلای ۱۸ عیار چقدر است؟"
    )

    assert (
        router.last_input.conversation_history[1].content
        == "منظورتان قیمت هر گرم طلاست؟"
    )


def test_chat_api_rejects_empty_message():
    router = FakeRouter(Route.CLARIFICATION)

    app = create_app(
        router=router,
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": ""},
        )

    assert response.status_code == 422
    assert router.last_input is None


def test_chat_api_dispatches_divar_search_and_closes_provider():
    router = FakeRouter(Route.DIVAR_SEARCH)
    provider = FakeDivarProvider()

    app = create_app(
        router=router,
        vector_store=FakeVectorStore(),
        divar_provider=provider,
    )

    with TestClient(app) as client:
        assert provider.connected is True

        response = client.post(
            "/api/v1/chat",
            json={"message": "پراید در تهران"},
        )

        assert response.status_code == 200

        data = response.json()

        assert data["routing_decision"]["route"] == "divar_search"
        assert data["data"]["status"] == "success"
        assert data["data"]["route"] == "divar_search"

        assert len(data["data"]["ads"]) == 1
        assert data["data"]["ads"][0]["token"] == "test-ad-001"
        assert data["data"]["ads"][0]["price_toman"] == 750_000_000

        assert provider.last_query["query"] == "پراید"
        assert provider.last_query["city"] == "tehran"

    assert provider.closed is True
    assert provider.connected is False


def test_chat_api_remains_available_when_divar_connection_fails():
    router = FakeRouter(Route.DIVAR_SEARCH)

    provider = FakeDivarProvider(
        connect_error=DivarProviderError("MCP connection failed")
    )

    app = create_app(
        router=router,
        vector_store=FakeVectorStore(),
        divar_provider=provider,
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": "پراید"},
        )

        assert response.status_code == 200

        data = response.json()

        assert data["routing_decision"]["route"] == "divar_search"
        assert data["data"]["status"] == "provider_unavailable"

    assert provider.closed is False
