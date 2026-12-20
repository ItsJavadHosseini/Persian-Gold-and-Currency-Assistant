from datetime import datetime

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    UnitNormalizer,
)
from persian_gold_and_currency_assistant.market_data.freshness import (
    FreshnessEvaluator,
)
from persian_gold_and_currency_assistant.market_data.models import (
    LatestMarketData,
    MarketQuote,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)


class MarketDataService:
    """Provide normalized and freshness-aware market data."""

    def __init__(
        self,
        repository: MarketDataRepository,
        normalizer: UnitNormalizer | None = None,
        freshness_evaluator: FreshnessEvaluator | None = None,
    ) -> None:
        self.repository = repository
        self.normalizer = normalizer or UnitNormalizer()
        self.freshness_evaluator = (
            freshness_evaluator or FreshnessEvaluator()
        )

    def get_all_latest(
        self,
        now: datetime | None = None,
    ) -> tuple[LatestMarketData, ...]:
        """Return the latest available quotes for all instruments."""

        instruments = self.repository.get_instruments()

        results = []

        for instrument in instruments:
            market_data = self.get_latest(
                instrument=instrument,
                now=now,
            )

            if market_data is not None:
                results.append(market_data)

        return tuple(results)



    def get_latest(
        self,
        instrument: str,
        now: datetime | None = None,
    ) -> LatestMarketData | None:
        """Return the latest quote from each source for an instrument."""

        history = self.repository.get_history(instrument)

        if not history:
            return None

        latest_by_source: dict[str, PriceQuote] = {}

        for quote in history:
            current = latest_by_source.get(quote.source_id)

            if (
                current is None
                or quote.retrieved_at > current.retrieved_at
            ):
                latest_by_source[quote.source_id] = quote

        market_quotes = tuple(
            self._enrich_quote(quote, now)
            for _, quote in sorted(latest_by_source.items())
        )

        return LatestMarketData(
            instrument=instrument,
            quotes=market_quotes,
        )

    def get_latest_by_source(
        self,
        instrument: str,
        source_id: str,
        now: datetime | None = None,
    ) -> MarketQuote | None:
        """Return the latest enriched quote from one source."""

        quote = self.repository.get_latest_by_source(
            instrument=instrument,
            source_id=source_id,
        )

        if quote is None:
            return None

        return self._enrich_quote(quote, now)

    def get_history(
        self,
        instrument: str,
        source_id: str | None = None,
        limit: int | None = None,
        now: datetime | None = None,
    ) -> tuple[MarketQuote, ...]:
        """Return enriched price history in chronological order."""

        quotes = self.repository.get_history(
            instrument=instrument,
            source_id=source_id,
            limit=limit,
        )

        return tuple(
            self._enrich_quote(quote, now)
            for quote in quotes
        )

    def _enrich_quote(
        self,
        quote: PriceQuote,
        now: datetime | None = None,
    ) -> MarketQuote:
        """Add normalized price and freshness information."""

        normalized_price = self.normalizer.normalize(quote)

        freshness = self.freshness_evaluator.evaluate(
            quote,
            now=now,
        )

        return MarketQuote(
            quote=quote,
            normalized_price=normalized_price,
            freshness=freshness,
        )