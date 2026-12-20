from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.market_data.freshness import (
    FreshnessEvaluator,
)
from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)


@pytest.fixture
def now():
    return datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc)


def make_quote(source_updated_at):
    return PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("252027000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime(2026, 12, 20, 10, 0, tzinfo=timezone.utc),
        source_updated_at=source_updated_at,
    )


def test_fresh_quote(now):
    evaluator = FreshnessEvaluator(max_age=timedelta(minutes=5))
    quote = make_quote(now - timedelta(minutes=2))

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.FRESH
    assert result.age == timedelta(minutes=2)
    assert result.max_age == timedelta(minutes=5)
    assert result.reason is None


def test_quote_at_max_age_boundary_is_fresh(now):
    evaluator = FreshnessEvaluator(max_age=timedelta(minutes=5))
    quote = make_quote(now - timedelta(minutes=5))

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.FRESH


def test_stale_quote(now):
    evaluator = FreshnessEvaluator(max_age=timedelta(minutes=5))
    quote = make_quote(now - timedelta(minutes=8))

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.STALE
    assert result.age == timedelta(minutes=8)


def test_missing_source_timestamp_is_unknown(now):
    evaluator = FreshnessEvaluator()
    quote = make_quote(None)

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.UNKNOWN
    assert result.age is None
    assert result.reason == "Source update timestamp is unavailable"


def test_naive_source_timestamp_is_unknown(now):
    evaluator = FreshnessEvaluator()
    naive_timestamp = datetime(2026, 12, 20, 9, 58)
    quote = make_quote(naive_timestamp)

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.UNKNOWN
    assert result.age is None
    assert "not timezone-aware" in result.reason


def test_future_source_timestamp_is_unknown(now):
    evaluator = FreshnessEvaluator()
    quote = make_quote(now + timedelta(minutes=1))

    result = evaluator.evaluate(quote, now=now)

    assert result.status == FreshnessStatus.UNKNOWN
    assert result.age is None
    assert "in the future" in result.reason


def test_naive_reference_time_is_rejected():
    evaluator = FreshnessEvaluator()
    quote = make_quote(
        datetime(2026, 12, 20, 9, 58, tzinfo=timezone.utc)
    )
    naive_now = datetime(2026, 12, 20, 10, 0)

    with pytest.raises(ValueError, match="now must be timezone-aware"):
        evaluator.evaluate(quote, now=naive_now)


@pytest.mark.parametrize(
    "max_age",
    [
        timedelta(0),
        timedelta(seconds=-1),
    ],
)
def test_non_positive_max_age_is_rejected(max_age):
    with pytest.raises(ValueError, match="max_age must be positive"):
        FreshnessEvaluator(max_age=max_age)