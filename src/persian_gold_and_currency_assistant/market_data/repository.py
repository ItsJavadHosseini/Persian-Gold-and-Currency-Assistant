from collections.abc import Iterable

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


class MarketDataRepository:
    """Retrieve market price quotes from one or more JSONL stores."""

    def __init__(
        self,
        store: PriceJSONLStore | Iterable[PriceJSONLStore],
    ) -> None:
        if isinstance(store, PriceJSONLStore):
            stores = (store,)
        else:
            stores = tuple(store)

        if not stores:
            raise ValueError("At least one price store is required")

        if not all(
            isinstance(item, PriceJSONLStore)
            for item in stores
        ):
            raise TypeError("All stores must be PriceJSONLStore instances")

        self.stores = stores

        # Preserve compatibility with existing single-store usage.
        self.store = stores[0]

    def get_latest(self, instrument: str) -> PriceQuote | None:
        """Return the latest quote for an instrument across all sources."""

        quotes = self._filter_quotes(instrument=instrument)

        if not quotes:
            return None

        return max(quotes, key=lambda quote: quote.retrieved_at)

    def get_latest_by_source(
        self,
        instrument: str,
        source_id: str,
    ) -> PriceQuote | None:
        """Return the latest quote for an instrument from one source."""

        quotes = self._filter_quotes(
            instrument=instrument,
            source_id=source_id,
        )

        if not quotes:
            return None

        return max(quotes, key=lambda quote: quote.retrieved_at)

    def get_history(
        self,
        instrument: str,
        source_id: str | None = None,
        limit: int | None = None,
    ) -> tuple[PriceQuote, ...]:
        """Return price history ordered from oldest to newest."""

        if limit is not None and limit <= 0:
            raise ValueError("limit must be positive")

        quotes = self._filter_quotes(
            instrument=instrument,
            source_id=source_id,
        )

        quotes.sort(key=lambda quote: quote.retrieved_at)

        if limit is not None:
            quotes = quotes[-limit:]

        return tuple(quotes)
    def get_instruments(self) -> tuple[str, ...]:
        """Return all unique instruments available across stores."""

        instruments = {
            quote.instrument
            for store in self.stores
            for quote in store.iter_quotes()
        }

        return tuple(sorted(instruments))

    def _filter_quotes(
        self,
        instrument: str,
        source_id: str | None = None,
    ) -> list[PriceQuote]:
        """Filter quotes across all stores."""

        return [
            quote
            for store in self.stores
            for quote in store.iter_quotes()
            if quote.instrument == instrument
            and (
                source_id is None
                or quote.source_id == source_id
            )
        ]