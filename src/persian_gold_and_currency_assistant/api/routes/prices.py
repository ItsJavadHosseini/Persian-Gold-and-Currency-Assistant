from fastapi import APIRouter, Depends, HTTPException, Query

from persian_gold_and_currency_assistant.api.dependencies import (
    get_market_data_service,
)
from persian_gold_and_currency_assistant.api.schemas.market_data import (
    FreshnessSchema,
    LatestMarketDataSchema,
    MarketQuoteSchema,
    NormalizedPriceSchema,
    PriceHistorySchema,
    PriceQuoteSchema,
)
from persian_gold_and_currency_assistant.market_data.models import (
    MarketQuote,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


router = APIRouter(
    prefix="/api/v1/prices",
    tags=["Prices"],
)


def serialize_market_quote(
    market_quote: MarketQuote,
) -> MarketQuoteSchema:
    """Convert an internal market quote into an API response."""

    freshness = market_quote.freshness

    return MarketQuoteSchema(
        quote=PriceQuoteSchema.model_validate(market_quote.quote),
        normalized_price=NormalizedPriceSchema.model_validate(
            market_quote.normalized_price
        ),
        freshness=FreshnessSchema(
            status=freshness.status,
            checked_at=freshness.checked_at,
            source_updated_at=freshness.source_updated_at,
            age_seconds=(
                freshness.age.total_seconds()
                if freshness.age is not None
                else None
            ),
            max_age_seconds=(
                freshness.max_age.total_seconds()
                if freshness.max_age is not None
                else None
            ),
            reason=freshness.reason,
        ),
    )


@router.get(
    "/latest",
    response_model=list[LatestMarketDataSchema],
)
def get_all_latest_prices(
    service: MarketDataService = Depends(get_market_data_service),
) -> list[LatestMarketDataSchema]:
    """Get the latest available prices for all instruments."""

    results = service.get_all_latest()

    return [
        LatestMarketDataSchema(
            instrument=result.instrument,
            quotes=[
                serialize_market_quote(quote)
                for quote in result.quotes
            ],
        )
        for result in results
    ]


@router.get(
    "/{instrument}",
    response_model=LatestMarketDataSchema,
)
def get_latest_prices(
    instrument: str,
    service: MarketDataService = Depends(get_market_data_service),
) -> LatestMarketDataSchema:
    """Get the latest available prices from all sources."""

    result = service.get_latest(instrument)

    if result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No price data found for instrument: {instrument}",
        )

    return LatestMarketDataSchema(
        instrument=result.instrument,
        quotes=[
            serialize_market_quote(quote)
            for quote in result.quotes
        ],
    )


@router.get(
    "/{instrument}/history",
    response_model=PriceHistorySchema,
)
def get_price_history(
    instrument: str,
    source_id: str | None = None,
    limit: int = Query(default=100, ge=1, le=1000),
    service: MarketDataService = Depends(get_market_data_service),
) -> PriceHistorySchema:
    """Get chronological price history for an instrument."""

    history = service.get_history(
        instrument=instrument,
        source_id=source_id,
        limit=limit,
    )

    items = [
        serialize_market_quote(quote)
        for quote in history
    ]

    return PriceHistorySchema(
        instrument=instrument,
        count=len(items),
        items=items,
    )