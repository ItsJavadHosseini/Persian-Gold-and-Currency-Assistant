from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from persian_gold_and_currency_assistant.api.main import create_app
from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


@pytest.fixture
def now():
    return datetime.now(timezone.utc)


@pytest.fixture
def api_client(tmp_path, now):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")
    repository = MarketDataRepository(store)
    service = MarketDataService(repository)

    quotes = [
        PriceQuote(
            source_id="tgju",
            instrument="gold_18k",
            value=Decimal("252000000"),
            unit="IRR",
            source_url="https://example.com/tgju",
            retrieved_at=now,
            source_updated_at=now - timedelta(minutes=1),
            raw_value="252,000,000",
        ),
        PriceQuote(
            source_id="estjt",
            instrument="gold_18k",
            value=Decimal("25000000"),
            unit="IRT",
            source_url="https://example.com/estjt",
            retrieved_at=now + timedelta(seconds=1),
            source_updated_at=None,
            raw_value="25,000,000",
        ),
    ]

    store.write_many(quotes)

    app = create_app(market_data_service=service)

    return TestClient(app)


def test_get_latest_prices(api_client):
    response = api_client.get("/api/v1/prices/gold_18k")

    assert response.status_code == 200

    data = response.json()

    assert data["instrument"] == "gold_18k"
    assert len(data["quotes"]) == 2

    sources = {
        item["quote"]["source_id"]: item
        for item in data["quotes"]
    }

    assert sources["tgju"]["quote"]["unit"] == "IRR"
    assert sources["estjt"]["quote"]["unit"] == "IRT"

    assert (
        sources["estjt"]["normalized_price"]["value"]
        == "250000000"
    )

    assert (
        sources["estjt"]["normalized_price"]["unit"]
        == "IRR"
    )


def test_get_price_history(api_client):
    response = api_client.get(
        "/api/v1/prices/gold_18k/history?limit=5"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["instrument"] == "gold_18k"
    assert data["count"] == 2
    assert len(data["items"]) == 2


def test_get_price_history_filters_by_source(api_client):
    response = api_client.get(
        "/api/v1/prices/gold_18k/history",
        params={
            "source_id": "tgju",
            "limit": 5,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["count"] == 1
    assert data["items"][0]["quote"]["source_id"] == "tgju"


def test_get_latest_prices_returns_404_for_unknown_instrument(
    api_client,
):
    response = api_client.get(
        "/api/v1/prices/unknown_instrument"
    )

    assert response.status_code == 404


def test_get_price_history_rejects_invalid_limit(api_client):
    response = api_client.get(
        "/api/v1/prices/gold_18k/history?limit=0"
    )

    assert response.status_code == 422

def test_get_all_latest_prices(api_client):
    response = api_client.get("/api/v1/prices/latest")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["instrument"] == "gold_18k"
    assert len(data[0]["quotes"]) == 2

    sources = {
        item["quote"]["source_id"]: item
        for item in data[0]["quotes"]
    }

    assert set(sources) == {"tgju", "estjt"}

    assert (
        sources["estjt"]["normalized_price"]["value"]
        == "250000000"
    )