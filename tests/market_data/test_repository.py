from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)


@pytest.fixture
def repository(tmp_path):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")
    return MarketDataRepository(store)


@pytest.fixture
def base_time():
    return datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def make_quote(
    source_id,
    instrument,
    value,
    retrieved_at,
):
    return PriceQuote(
        source_id=source_id,
        instrument=instrument,
        value=Decimal(str(value)),
        unit="IRR",
        source_url=f"https://example.com/{source_id}",
        retrieved_at=retrieved_at,
    )


def test_get_latest_returns_newest_quote_across_sources(
    repository,
    base_time,
):
    quotes = [
        make_quote("tgju", "gold_18k", "250000000", base_time),
        make_quote(
            "estjt",
            "gold_18k",
            "251000000",
            base_time + timedelta(minutes=2),
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            base_time + timedelta(minutes=1),
        ),
    ]

    repository.store.write_many(quotes)

    result = repository.get_latest("gold_18k")

    assert result == quotes[1]


def test_get_latest_returns_none_when_instrument_is_missing(
    repository,
):
    result = repository.get_latest("gold_18k")

    assert result is None


def test_get_latest_by_source_returns_correct_source(
    repository,
    base_time,
):
    quotes = [
        make_quote("tgju", "gold_18k", "250000000", base_time),
        make_quote(
            "estjt",
            "gold_18k",
            "251000000",
            base_time + timedelta(minutes=3),
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            base_time + timedelta(minutes=2),
        ),
    ]

    repository.store.write_many(quotes)

    result = repository.get_latest_by_source(
        instrument="gold_18k",
        source_id="tgju",
    )

    assert result == quotes[2]


def test_get_latest_by_source_returns_none_when_source_is_missing(
    repository,
    base_time,
):
    quote = make_quote(
        "tgju",
        "gold_18k",
        "250000000",
        base_time,
    )
    repository.store.write(quote)

    result = repository.get_latest_by_source(
        instrument="gold_18k",
        source_id="estjt",
    )

    assert result is None


def test_get_history_is_ordered_oldest_to_newest(
    repository,
    base_time,
):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            base_time + timedelta(minutes=2),
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "250000000",
            base_time,
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "251000000",
            base_time + timedelta(minutes=1),
        ),
    ]

    repository.store.write_many(quotes)

    result = repository.get_history("gold_18k")

    assert result == (quotes[1], quotes[2], quotes[0])


def test_get_history_filters_by_source(
    repository,
    base_time,
):
    quotes = [
        make_quote("tgju", "gold_18k", "250000000", base_time),
        make_quote(
            "estjt",
            "gold_18k",
            "251000000",
            base_time + timedelta(minutes=1),
        ),
        make_quote(
            "tgju",
            "gold_18k",
            "252000000",
            base_time + timedelta(minutes=2),
        ),
    ]

    repository.store.write_many(quotes)

    result = repository.get_history(
        instrument="gold_18k",
        source_id="tgju",
    )

    assert result == (quotes[0], quotes[2])


def test_get_history_respects_limit(
    repository,
    base_time,
):
    quotes = [
        make_quote(
            "tgju",
            "gold_18k",
            str(250000000 + index),
            base_time + timedelta(minutes=index),
        )
        for index in range(4)
    ]

    repository.store.write_many(quotes)

    result = repository.get_history(
        instrument="gold_18k",
        limit=2,
    )

    assert result == (quotes[2], quotes[3])


def test_get_history_rejects_non_positive_limit(repository):
    with pytest.raises(ValueError, match="limit must be positive"):
        repository.get_history(
            instrument="gold_18k",
            limit=0,
        )

def test_repository_reads_from_multiple_stores(
    tmp_path,
    base_time,
):
    tgju_store = PriceJSONLStore(
        tmp_path / "tgju_prices.jsonl"
    )
    estjt_store = PriceJSONLStore(
        tmp_path / "estjt_prices.jsonl"
    )

    tgju_quote = make_quote(
        "tgju",
        "gold_18k",
        "252000000",
        base_time,
    )
    estjt_quote = make_quote(
        "estjt",
        "gold_18k",
        "250000000",
        base_time + timedelta(minutes=1),
    )

    tgju_store.write(tgju_quote)
    estjt_store.write(estjt_quote)

    repository = MarketDataRepository(
        [tgju_store, estjt_store]
    )

    result = repository.get_history("gold_18k")

    assert result == (tgju_quote, estjt_quote)


def test_repository_filters_sources_across_multiple_stores(
    tmp_path,
    base_time,
):
    tgju_store = PriceJSONLStore(
        tmp_path / "tgju_prices.jsonl"
    )
    estjt_store = PriceJSONLStore(
        tmp_path / "estjt_prices.jsonl"
    )

    tgju_quote = make_quote(
        "tgju",
        "gold_18k",
        "252000000",
        base_time,
    )
    estjt_quote = make_quote(
        "estjt",
        "gold_18k",
        "250000000",
        base_time + timedelta(minutes=1),
    )

    tgju_store.write(tgju_quote)
    estjt_store.write(estjt_quote)

    repository = MarketDataRepository(
        [tgju_store, estjt_store]
    )

    result = repository.get_latest_by_source(
        instrument="gold_18k",
        source_id="estjt",
    )

    assert result == estjt_quote


def test_repository_rejects_empty_store_collection():
    with pytest.raises(
        ValueError,
        match="At least one price store is required",
    ):
        MarketDataRepository([])

def test_get_instruments_returns_unique_sorted_instruments(tmp_path):
    from datetime import datetime, timezone
    from decimal import Decimal

    store = PriceJSONLStore(tmp_path / "prices.jsonl")
    now = datetime.now(timezone.utc)

    store.write_many([
        make_quote(
            instrument="usd",
            source_id="tgju",
            value=Decimal("100"),
            retrieved_at=now,
        ),
        make_quote(
            instrument="gold_18k",
            source_id="tgju",
            value=Decimal("200"),
            retrieved_at=now,
        ),
        make_quote(
            instrument="usd",
            source_id="estjt",
            value=Decimal("110"),
            retrieved_at=now,
        ),
    ])

    repository = MarketDataRepository(store)

    assert repository.get_instruments() == ("gold_18k", "usd")