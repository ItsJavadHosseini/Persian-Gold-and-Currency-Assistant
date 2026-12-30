from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

from fastapi.testclient import TestClient

from persian_gold_and_currency_assistant.api.main import create_app
from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessResult,
    FreshnessStatus,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
)


class FakeRouter:
    def __init__(self, route: Route) -> None:
        self.route = route

    async def classify(self, routing_input):
        return RoutingDecision(
            route=self.route,
            provider="test-router",
            confidence=1.0,
            reason="API market handler integration test",
        )


class FakeVectorStore:
    """Prevent initialization of a real Qdrant instance."""


class FakeMarketDataService:
    def __init__(self, market_data=None) -> None:
        self.market_data = market_data

    def get_latest(self, instrument: str):
        return self.market_data


def build_fake_market_data():
    now = datetime.now(timezone.utc)

    quote = SimpleNamespace(
        source_id="test-source",
        retrieved_at=now,
        source_url="https://example.com/price",
    )

    normalized_price = SimpleNamespace(
        value=Decimal("250000000"),
    )

    freshness = FreshnessResult(
        status=FreshnessStatus.FRESH,
        checked_at=now,
        source_updated_at=now,
    )

    market_quote = SimpleNamespace(
        quote=quote,
        normalized_price=normalized_price,
        freshness=freshness,
    )

    return SimpleNamespace(
        instrument="gold_18k",
        quotes=(market_quote,),
    )


def test_chat_api_dispatches_quote_request():
    app = create_app(
        router=FakeRouter(Route.QUOTE),
        market_data_service=FakeMarketDataService(
            build_fake_market_data()
        ),
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": "قیمت طلای ۱۸ عیار چقدر است؟"},
        )

    assert response.status_code == 200

    body = response.json()

    assert body["routing_decision"]["route"] == "quote"
    assert body["data"]["status"] == "success"
    assert body["data"]["instrument"] == "gold_18k"

    assert len(body["data"]["quotes"]) == 1

    quote = body["data"]["quotes"][0]

    assert quote["source_id"] == "test-source"
    assert quote["value_toman"] == "25000000"
    assert quote["unit"] == "IRT"
    assert quote["freshness"] == "fresh"

    assert "25,000,000 تومان" in body["message"]


def test_chat_api_handles_unavailable_quote():
    app = create_app(
        router=FakeRouter(Route.QUOTE),
        market_data_service=FakeMarketDataService(None),
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": "قیمت طلای ۱۸ عیار"},
        )

    assert response.status_code == 200

    body = response.json()

    assert body["routing_decision"]["route"] == "quote"
    assert body["data"]["status"] == "data_unavailable"
    assert body["data"]["instrument"] == "gold_18k"


def test_chat_api_dispatches_calculation_request():
    app = create_app(
        router=FakeRouter(Route.CALCULATION),
        market_data_service=FakeMarketDataService(),
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={
                "message": "ارزش کل ۲ گرم طلا با قیمت هر گرم ۲۵۰۰۰۰۰۰ تومان چقدر است؟"
            },
        )

    assert response.status_code == 200

    body = response.json()

    assert body["routing_decision"]["route"] == "calculation"
    assert body["data"]["status"] == "success"
    assert body["data"]["calculation_type"] == "total"
    assert body["data"]["quantity"] == "2"
    assert body["data"]["unit_price"] == "25000000"
    assert body["data"]["result"] == "50000000"


def test_chat_api_handles_incomplete_calculation_request():
    app = create_app(
        router=FakeRouter(Route.CALCULATION),
        market_data_service=FakeMarketDataService(),
        vector_store=FakeVectorStore(),
    )

    with TestClient(app) as client:
        response = client.post(
            "/api/v1/chat",
            json={"message": "ارزش کل طلا چقدر است؟"},
        )

    assert response.status_code == 200

    body = response.json()

    assert body["routing_decision"]["route"] == "calculation"
    assert body["data"]["status"] == "clarification_required"
    assert "وزن و قیمت" in body["message"]
