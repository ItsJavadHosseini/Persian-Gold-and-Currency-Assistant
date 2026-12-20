from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    UnitNormalizer,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.market_data.freshness import (
    FreshnessEvaluator,
)
from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


@pytest.fixture
def now():
    return datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def service(tmp_path):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")
    repository = MarketDataRepository(store)

    return MarketDataService(
        repository=repository,
        normalizer=UnitNormalizer(),
        freshness_evaluator=FreshnessEvaluator(
            max_age=timedelta(minutes=5)
        ),
    )


def make_quote(
    source_id,
    instrument,
    value,
    unit,
    retrieved_at,
    source_updated_at=None,
):
    return PriceQuote(
        source_id=source_id,
        instrument=instrument,
        value=Decimal(str(value)),
        unit=unit,
        source_url=f"https://example.com/{source_id}",
        retrieved_at=retrieved_at,
        source_updated_at=source_updated_at,
    )


def test_get_latest_returns_latest_quote_from_each_source(
    service,
    now,
):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            "IRR",
            now,
            now - timedelta(minutes=2),
        ),
        make_quote(
            "estjt",
            "gold_18k",
            "25000000",
            "IRT",
            now + timedelta(minutes=1),
            None,
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "251000000",
            "IRR",
            now - timedelta(minutes=1),
            now - timedelta(minutes=3),
        ),
    ]

    service.repository.store.write_many(quotes)

    result = service.get_latest("gold_18k", now=now)

    assert result is not None
    assert result.instrument == "gold_18k"
    assert len(result.quotes) == 2

    results_by_source = {
        item.quote.source_id: item
        for item in result.quotes
    }

    assert results_by_source["tgju"].quote == quotes[0]
    assert results_by_source["estjt"].quote == quotes[1]


def test_get_latest_returns_none_when_no_quotes_exist(service, now):
    result = service.get_latest("gold_18k", now=now)

    assert result is None


def test_get_latest_normalizes_irr_without_changing_original(
    service,
    now,
):
    quote = make_quote(
        "tgju",
        "gold_18k",
        "252000000",
        "IRR",
        now,
        now - timedelta(minutes=1),
    )
    service.repository.store.write(quote)

    result = service.get_latest_by_source(
        "gold_18k",
        "tgju",
        now=now,
    )

    assert result is not None
    assert result.normalized_price.value == Decimal("252000000")
    assert result.normalized_price.unit == "IRR"
    assert result.quote.value == Decimal("252000000")
    assert result.quote.unit == "IRR"


def test_get_latest_normalizes_irt_to_irr(service, now):
    quote = make_quote(
        "estjt",
        "gold_18k",
        "25000000",
        "IRT",
        now,
        None,
    )
    service.repository.store.write(quote)

    result = service.get_latest_by_source(
        "gold_18k",
        "estjt",
        now=now,
    )

    assert result is not None
    assert result.normalized_price.value == Decimal("250000000")
    assert result.normalized_price.unit == "IRR"
    assert result.normalized_price.conversion_factor == Decimal("10")
    assert result.quote.value == Decimal("25000000")
    assert result.quote.unit == "IRT"


def test_get_latest_includes_freshness_status(service, now):
    quote = make_quote(
        "tgju",
        "gold_18k",
        "252000000",
        "IRR",
        now,
        now - timedelta(minutes=2),
    )
    service.repository.store.write(quote)

    result = service.get_latest_by_source(
        "gold_18k",
        "tgju",
        now=now,
    )

    assert result is not None
    assert result.freshness.status == FreshnessStatus.FRESH


def test_missing_source_timestamp_produces_unknown_freshness(
    service,
    now,
):
    quote = make_quote(
        "estjt",
        "gold_18k",
        "25000000",
        "IRT",
        now,
        None,
    )
    service.repository.store.write(quote)

    result = service.get_latest_by_source(
        "gold_18k",
        "estjt",
        now=now,
    )

    assert result is not None
    assert result.freshness.status == FreshnessStatus.UNKNOWN


def test_get_history_returns_enriched_quotes_in_order(
    service,
    now,
):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            "IRR",
            now + timedelta(minutes=2),
            now + timedelta(minutes=1),
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "250000000",
            "IRR",
            now,
            now - timedelta(minutes=1),
        ),
    ]

    service.repository.store.write_many(quotes)

    result = service.get_history("gold_18k", now=now)

    assert len(result) == 2
    assert result[0].quote == quotes[1]
    assert result[1].quote == quotes[0]
    assert all(item.normalized_price.unit == "IRR" for item in result)


def test_get_history_filters_by_source(service, now):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            "IRR",
            now,
            now - timedelta(minutes=1),
        ),
        make_quote(
            "estjt",
            "gold_18k",
            "25000000",
            "IRT",
            now + timedelta(minutes=1),
            None,
        ),
    ]

    service.repository.store.write_many(quotes)

    result = service.get_history(
        instrument="gold_18k",
        source_id="tgju",
        now=now,
    )

    assert len(result) == 1
    assert result[0].quote.source_id == "tgju"


def test_get_history_respects_limit(service, now):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            str(250000000 + index),
            "IRR",
            now + timedelta(minutes=index),
            now + timedelta(minutes=index),
        )
        for index in range(3)
    ]

    service.repository.store.write_many(quotes)

    result = service.get_history(
        instrument="gold_18k",
        limit=2,
        now=now,
    )

    assert len(result) == 2
    assert result[0].quote == quotes[1]
    assert result[1].quote == quotes[2]
def test_get_all_latest_returns_latest_quotes_for_all_instruments(
    service,
    now,
):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            "IRR",
            now,
            now - timedelta(minutes=1),
        ),
        make_quote(
            "estjt",
            "gold_18k",
            "25000000",
            "IRT",
            now + timedelta(minutes=1),
            None,
        ),
        make_quote(
            "tgju",
            "usd",
            "2875000",
            "IRR",
            now,
            now - timedelta(minutes=1),
        ),
    ]

    service.repository.store.write_many(quotes)

    result = service.get_all_latest(now=now)

    assert len(result) == 2

    instruments = {
        item.instrument: item
        for item in result
    }

    assert set(instruments) == {"gold_18k", "usd"}

    assert len(instruments["gold_18k"].quotes) == 2
    assert len(instruments["usd"].quotes) == 1

    gold_sources = {
        item.quote.source_id
        for item in instruments["gold_18k"].quotes
    }

    assert gold_sources == {"tgju", "estjt"}

    assert all(
        item.normalized_price.unit == "IRR"
        for market_data in result
        for item in market_data.quotes
    )