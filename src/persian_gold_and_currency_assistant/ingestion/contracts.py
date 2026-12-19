from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass(frozen=True, slots=True)
class FetchedPage:
    source_id: str
    requested_url: str
    status_code: int
    content_type: str
    body: bytes
    retrieved_at: datetime


@dataclass(frozen=True, slots=True)
class CrawledDocument:
    source_id: str
    source_url: str
    canonical_url: str
    title: str
    content: str
    content_type: str
    retrieved_at: datetime
    content_hash: str
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PriceQuote:
    source_id: str
    instrument: str
    value: Decimal
    unit: str
    source_url: str
    retrieved_at: datetime
    source_updated_at: datetime | None = None
    raw_value: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.value <= 0:
            raise ValueError("Price value must be greater than zero.")

        if not self.source_id:
            raise ValueError("source_id cannot be empty.")

        if not self.instrument:
            raise ValueError("instrument cannot be empty.")

        if not self.source_url:
            raise ValueError("source_url cannot be empty.")

        if not self.unit:
            raise ValueError("unit cannot be empty.")