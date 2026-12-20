from fastapi import Request

from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


def get_market_data_service(request: Request) -> MarketDataService:
    """Retrieve the market data service from application state."""

    service = request.app.state.market_data_service

    if not isinstance(service, MarketDataService):
        raise RuntimeError("MarketDataService is not configured.")

    return service