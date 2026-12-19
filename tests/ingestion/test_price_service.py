
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock
from datetime import timedelta

from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
    PriceValidationError,
)
from persian_gold_and_currency_assistant.ingestion.validators.price_validator import (
    PriceQuoteValidator,
)
import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import (
    FetchedPage,
    PriceQuote,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
)


def make_page(status_code: int = 200) -> FetchedPage:
    return FetchedPage(
        source_id="tgju",
        requested_url="https://www.tgju.org/profile/geram18",
        status_code=status_code,
        content_type="text/html",
        body=b"<html></html>",
        retrieved_at=datetime.now(timezone.utc),
    )


def make_quote() -> PriceQuote:
    return PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("251861000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime.now(timezone.utc),
    )


def test_get_quote_fetches_and_extracts_price():
    source = Mock()
    extractor = Mock()

    source.fetch.return_value = make_page()
    extractor.extract.return_value = make_quote()

    service = PriceService(source, extractor)

    quote = service.get_quote(
        "https://www.tgju.org/profile/geram18"
    )

    assert quote.instrument == "gold_18k"
    assert quote.value == Decimal("251861000")

    source.fetch.assert_called_once()
    extractor.extract.assert_called_once_with(source.fetch.return_value)


def test_get_quote_rejects_http_error():
    source = Mock()
    extractor = Mock()

    source.fetch.return_value = make_page(status_code=500)

    service = PriceService(source, extractor)

    with pytest.raises(RuntimeError, match="HTTP 500"):
        service.get_quote(
            "https://www.tgju.org/profile/geram18"
        )

    extractor.extract.assert_not_called()


def test_get_quote_saves_quote_to_store():
    source = Mock()
    extractor = Mock()
    store = Mock()

    page = make_page()
    quote = make_quote()

    source.fetch.return_value = page
    extractor.extract.return_value = quote

    service = PriceService(source, extractor, store)

    result = service.get_quote(page.requested_url)

    assert result == quote
    store.write.assert_called_once_with(quote)


def test_get_quote_does_not_save_when_extraction_fails():
    source = Mock()
    extractor = Mock()
    store = Mock()

    source.fetch.return_value = make_page()
    extractor.extract.side_effect = ValueError("Invalid price")

    service = PriceService(source, extractor, store)

    with pytest.raises(ValueError, match="Invalid price"):
        service.get_quote(
            "https://www.tgju.org/profile/geram18"
        )

    store.write.assert_not_called()


def test_get_quote_works_without_store():
    source = Mock()
    extractor = Mock()

    quote = make_quote()

    source.fetch.return_value = make_page()
    extractor.extract.return_value = quote

    service = PriceService(source, extractor)

    result = service.get_quote(
        "https://www.tgju.org/profile/geram18"
    )

    assert result == quote


def test_get_quote_with_validation_returns_quote_and_result():
    source = Mock()
    extractor = Mock()

    quote = make_quote()
    source.fetch.return_value = make_page()
    extractor.extract.return_value = quote

    service = PriceService(source, extractor)

    result = service.get_quote_with_validation(
        "https://www.tgju.org/profile/geram18"
    )

    assert result.quote == quote
    assert result.validation.is_valid is True
    assert any(
        "timestamp is unavailable" in warning
        for warning in result.validation.warnings
    )


def test_invalid_quote_is_not_saved():
    source = Mock()
    extractor = Mock()
    store = Mock()

    quote = make_quote()
    quote = PriceQuote(
        source_id=quote.source_id,
        instrument=quote.instrument,
        value=quote.value,
        unit=quote.unit,
        source_url=quote.source_url,
        retrieved_at=datetime.now(timezone.utc) + timedelta(minutes=10),
    )

    source.fetch.return_value = make_page()
    extractor.extract.return_value = quote

    service = PriceService(source, extractor, store)

    with pytest.raises(PriceValidationError) as error:
        service.get_quote(
            "https://www.tgju.org/profile/geram18"
        )

    assert error.value.result.is_valid is False
    store.write.assert_not_called()


def test_warning_quote_is_saved_and_warnings_are_returned():
    source = Mock()
    extractor = Mock()
    store = Mock()

    quote = make_quote()
    source.fetch.return_value = make_page()
    extractor.extract.return_value = quote

    service = PriceService(source, extractor, store)

    result = service.get_quote_with_validation(
        "https://www.tgju.org/profile/geram18"
    )

    assert result.validation.is_valid is True
    assert result.validation.warnings
    store.write.assert_called_once_with(quote)


def test_get_quote_preserves_original_return_type():
    source = Mock()
    extractor = Mock()

    quote = make_quote()
    source.fetch.return_value = make_page()
    extractor.extract.return_value = quote

    service = PriceService(source, extractor)

    result = service.get_quote(
        "https://www.tgju.org/profile/geram18"
    )

    assert isinstance(result, PriceQuote)
    assert result == quote

@pytest.mark.parametrize(
    ("unit", "value", "expected_value"),
    [
        ("IRR", Decimal("251861000"), Decimal("251861000")),
        ("IRT", Decimal("25052000"), Decimal("250520000")),
    ],
)
def test_get_quote_with_validation_returns_normalized_price(
    unit,
    value,
    expected_value,
):
    source = Mock()
    extractor = Mock()
    store = Mock()

    original_quote = PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=value,
        unit=unit,
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime.now(timezone.utc),
    )

    source.fetch.return_value = make_page()
    extractor.extract.return_value = original_quote

    service = PriceService(source, extractor, store)

    result = service.get_quote_with_validation(
        "https://www.tgju.org/profile/geram18"
    )

    # Check normalized price.
    assert result.normalized_price.value == expected_value
    assert result.normalized_price.unit == "IRR"

    # Check conversion factor.
    expected_factor = Decimal("1") if unit == "IRR" else Decimal("10")
    assert result.normalized_price.conversion_factor == expected_factor

    # Ensure original quote remains unchanged.
    assert result.quote == original_quote
    assert result.quote.value == value
    assert result.quote.unit == unit

    # Ensure storage preserves the original quote.
    store.write.assert_called_once_with(original_quote)