from fastapi import Request

from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)
from persian_gold_and_currency_assistant.orchestration.orchestrator import (
    Orchestrator,
)


def get_market_data_service(request: Request) -> MarketDataService:
    """Retrieve the market data service from application state."""

    service = request.app.state.market_data_service

    if not isinstance(service, MarketDataService):
        raise RuntimeError("MarketDataService is not configured.")

    return service


def get_orchestrator(request: Request) -> Orchestrator:
    """Retrieve the assistant orchestrator from application state."""

    orchestrator = request.app.state.orchestrator

    if not isinstance(orchestrator, Orchestrator):
        raise RuntimeError("Orchestrator is not configured.")

    return orchestrator