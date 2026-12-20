from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)


class APIBaseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class PriceQuoteSchema(APIBaseModel):
    source_id: str
    instrument: str
    value: Decimal
    unit: str
    source_url: str
    retrieved_at: datetime
    source_updated_at: datetime | None
    raw_value: str


class NormalizedPriceSchema(APIBaseModel):
    value: Decimal
    unit: str
    conversion_factor: Decimal
    original_value: Decimal
    original_unit: str


class FreshnessSchema(APIBaseModel):
    status: FreshnessStatus
    checked_at: datetime
    source_updated_at: datetime | None
    age_seconds: float | None = None
    max_age_seconds: float | None = None
    reason: str | None = None


class MarketQuoteSchema(APIBaseModel):
    quote: PriceQuoteSchema
    normalized_price: NormalizedPriceSchema
    freshness: FreshnessSchema


class LatestMarketDataSchema(APIBaseModel):
    instrument: str
    quotes: list[MarketQuoteSchema]


class PriceHistorySchema(APIBaseModel):
    instrument: str
    count: int = Field(ge=0)
    items: list[MarketQuoteSchema]


class HealthResponse(APIBaseModel):
    status: str
    version: str