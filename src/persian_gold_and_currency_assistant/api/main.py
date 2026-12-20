from pathlib import Path

from fastapi import FastAPI

from persian_gold_and_currency_assistant.api.routes import health
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.api.routes import prices

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def build_market_data_service() -> MarketDataService:
    """Build the market data service using local price stores."""

    tgju_store = PriceJSONLStore(
        PROJECT_ROOT / "data/prices/tgju_prices.jsonl"
    )

    estjt_store = PriceJSONLStore(
        PROJECT_ROOT / "data/prices/estjt_prices.jsonl"
    )

    repository = MarketDataRepository(
        store=[tgju_store, estjt_store]
    )

    return MarketDataService(repository)


def create_app(
    market_data_service: MarketDataService | None = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""

    app = FastAPI(
        title="Persian Gold and Currency Assistant",
        description="API for Persian gold and currency market data.",
        version="0.1.0",
    )

    app.state.market_data_service = (
        market_data_service or build_market_data_service()
    )

    app.include_router(health.router)
    app.include_router(prices.router)
    return app


app = create_app()
