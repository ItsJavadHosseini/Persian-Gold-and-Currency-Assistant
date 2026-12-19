from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.validators.price_validator import (
    PriceQuoteValidator,
)


NOW = datetime(2026, 12, 19, 16, 30, tzinfo=timezone.utc)


def create_quote(
    *,
    retrieved_at=None,
    source_updated_at=None,
    unit="IRR",
    value=Decimal("250000000"),
):
    return PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=value,
        unit=unit,
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=retrieved_at or NOW,
        source_updated_at=source_updated_at,
    )


def test_valid_quote():
    validator = PriceQuoteValidator()

    result = validator.validate(
        create_quote(source_updated_at=NOW - timedelta(seconds=30)),
        now=NOW,
    )

    assert result.is_valid is True
    assert result.errors == ()
    assert result.warnings == ()


def test_unknown_unit_generates_warning():
    validator = PriceQuoteValidator()

    result = validator.validate(
        create_quote(unit="UNKNOWN"),
        now=NOW,
    )

    assert result.is_valid is True
    assert any("unit is unknown" in warning for warning in result.warnings)


def test_missing_source_timestamp_generates_warning():
    validator = PriceQuoteValidator()

    result = validator.validate(
        create_quote(),
        now=NOW,
    )

    assert result.is_valid is True
    assert any(
        "timestamp is unavailable" in warning
        for warning in result.warnings
    )


def test_stale_quote_generates_warning():
    validator = PriceQuoteValidator(
        max_age=timedelta(minutes=5)
    )

    result = validator.validate(
        create_quote(
            retrieved_at=NOW - timedelta(minutes=10),
            source_updated_at=NOW - timedelta(minutes=10),
        ),
        now=NOW,
    )

    assert result.is_valid is True
    assert any("Quote is stale" in warning for warning in result.warnings)


def test_future_retrieval_timestamp_is_invalid():
    validator = PriceQuoteValidator()

    result = validator.validate(
        create_quote(retrieved_at=NOW + timedelta(minutes=1)),
        now=NOW,
    )

    assert result.is_valid is False
    assert any("retrieved_at cannot be in the future" in error
               for error in result.errors)


def test_naive_retrieval_timestamp_is_invalid():
    validator = PriceQuoteValidator()

    naive_time = datetime(2026, 12, 19, 16, 30)

    result = validator.validate(
        create_quote(retrieved_at=naive_time),
        now=NOW,
    )

    assert result.is_valid is False
    assert any("retrieved_at must be timezone-aware" in error
               for error in result.errors)


def test_future_source_timestamp_is_invalid():
    validator = PriceQuoteValidator()

    result = validator.validate(
        create_quote(source_updated_at=NOW + timedelta(minutes=1)),
        now=NOW,
    )

    assert result.is_valid is False
    assert any("source_updated_at cannot be in the future" in error
               for error in result.errors)


def test_invalid_max_age():
    with pytest.raises(ValueError):
        PriceQuoteValidator(max_age=timedelta(seconds=0))


from datetime import datetime, timedelta, timezone
from decimal import Decimal

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.validators.price_validator import (
    PriceQuoteValidator,
)


def make_quote(source_updated_at):
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)

    return PriceQuote(
        source_id="test",
        instrument="gold_18k",
        value=Decimal("250000000"),
        unit="IRR",
        source_url="https://example.com",
        retrieved_at=now,
        source_updated_at=source_updated_at,
    )


def test_stale_source_timestamp_produces_warning():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    source_time = now - timedelta(minutes=10)

    validator = PriceQuoteValidator(
        max_source_age=timedelta(minutes=5)
    )

    result = validator.validate(make_quote(source_time), now=now)

    assert result.is_valid is True
    assert any("Source data is stale" in warning for warning in result.warnings)


def test_source_timestamp_within_limit_has_no_stale_warning():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    source_time = now - timedelta(minutes=3)

    validator = PriceQuoteValidator(
        max_source_age=timedelta(minutes=5)
    )

    result = validator.validate(make_quote(source_time), now=now)

    assert result.is_valid is True
    assert not any("Source data is stale" in warning for warning in result.warnings)


def test_source_timestamp_older_than_30_minutes_produces_warning():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    source_time = now - timedelta(minutes=35)

    validator = PriceQuoteValidator(
        max_source_age=timedelta(minutes=5)
    )

    result = validator.validate(make_quote(source_time), now=now)

    assert result.is_valid is True
    assert any("Source data is stale" in warning for warning in result.warnings)


def test_naive_source_timestamp_is_invalid():
    source_time = datetime(2026, 12, 19, 11, 55)

    validator = PriceQuoteValidator()

    result = validator.validate(make_quote(source_time))

    assert result.is_valid is False
    assert "source_updated_at must be timezone-aware." in result.errors


def test_future_source_timestamp_is_invalid():
    now = datetime(2026, 12, 19, 12, 0, tzinfo=timezone.utc)
    source_time = now + timedelta(minutes=1)

    validator = PriceQuoteValidator()

    result = validator.validate(make_quote(source_time), now=now)

    assert result.is_valid is False
    assert "source_updated_at cannot be in the future." in result.errors


def test_missing_source_timestamp_produces_warning():
    validator = PriceQuoteValidator()

    result = validator.validate(make_quote(None))

    assert result.is_valid is True
    assert "Source update timestamp is unavailable." in result.warnings
