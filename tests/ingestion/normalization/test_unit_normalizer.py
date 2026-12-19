
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    NormalizedPrice,
    UnitNormalizer,
)


@pytest.fixture
def normalizer() -> UnitNormalizer:
    return UnitNormalizer()


@pytest.fixture
def irr_quote() -> PriceQuote:
    return PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("252027000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime.now(timezone.utc),
    )


@pytest.fixture
def irt_quote() -> PriceQuote:
    return PriceQuote(
        source_id="estjt",
        instrument="gold_18k",
        value=Decimal("25052000"),
        unit="IRT",
        source_url="https://www.estjt.ir/",
        retrieved_at=datetime.now(timezone.utc),
    )


def test_normalizes_irr_without_changing_value(
    normalizer: UnitNormalizer,
    irr_quote: PriceQuote,
) -> None:
    result = normalizer.normalize(irr_quote)

    assert isinstance(result, NormalizedPrice)
    assert result.value == Decimal("252027000")
    assert result.unit == "IRR"
    assert result.conversion_factor == Decimal("1")


def test_normalizes_irt_to_irr(
    normalizer: UnitNormalizer,
    irt_quote: PriceQuote,
) -> None:
    result = normalizer.normalize(irt_quote)

    assert result.value == Decimal("250520000")
    assert result.unit == "IRR"
    assert result.conversion_factor == Decimal("10")


def test_preserves_original_quote(
    normalizer: UnitNormalizer,
    irt_quote: PriceQuote,
) -> None:
    result = normalizer.normalize(irt_quote)

    assert result.original_quote is irt_quote
    assert result.original_value == Decimal("25052000")
    assert result.original_unit == "IRT"

    assert irt_quote.value == Decimal("25052000")
    assert irt_quote.unit == "IRT"


def test_rejects_unsupported_unit(
    normalizer: UnitNormalizer,
) -> None:
    quote = PriceQuote(
        source_id="unknown",
        instrument="gold_18k",
        value=Decimal("1000"),
        unit="USD",
        source_url="https://example.com/",
        retrieved_at=datetime.now(timezone.utc),
    )

    with pytest.raises(ValueError, match="Unsupported price unit"):
        normalizer.normalize(quote)


def test_preserves_decimal_precision(
    normalizer: UnitNormalizer,
) -> None:
    quote = PriceQuote(
        source_id="test",
        instrument="gold_18k",
        value=Decimal("123.456789"),
        unit="IRT",
        source_url="https://example.com/",
        retrieved_at=datetime.now(timezone.utc),
    )

    result = normalizer.normalize(quote)

    assert result.value == Decimal("1234.567890")
