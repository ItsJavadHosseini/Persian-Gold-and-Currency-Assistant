from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    NormalizedPrice,
)


class FreshnessStatus(str, Enum):
    """Possible freshness states for a market price."""

    FRESH = "fresh"
    STALE = "stale"
    UNKNOWN = "unknown"


@dataclass(frozen=True, slots=True)
class FreshnessResult:
    """Freshness assessment based on the source update timestamp."""

    status: FreshnessStatus
    checked_at: datetime
    source_updated_at: datetime | None
    age: timedelta | None = None
    max_age: timedelta | None = None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class MarketQuote:
    """A price quote enriched with normalized value and freshness."""

    quote: PriceQuote
    normalized_price: NormalizedPrice
    freshness: FreshnessResult


@dataclass(frozen=True, slots=True)
class LatestMarketData:
    """Latest available quote from each source for one instrument."""

    instrument: str
    quotes: tuple[MarketQuote, ...]