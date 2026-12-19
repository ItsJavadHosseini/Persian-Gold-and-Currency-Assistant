
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


@pytest.fixture
def quote() -> PriceQuote:
    return PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("251861000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime(2026, 12, 19, 14, 0, tzinfo=timezone.utc),
        raw_value="251,861,000",
        metadata={"http_status": 200},
    )


def test_write_and_read_quote(tmp_path, quote):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")

    store.write(quote)

    quotes = store.read_all()

    assert len(quotes) == 1
    assert quotes[0] == quote
    assert isinstance(quotes[0].value, Decimal)


def test_write_many_quotes(tmp_path, quote):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")

    second_quote = PriceQuote(
        source_id="tgju",
        instrument="usd",
        value=Decimal("2865000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/price_dollar_rl",
        retrieved_at=quote.retrieved_at,
    )

    store.write_many([quote, second_quote])

    quotes = store.read_all()

    assert len(quotes) == 2
    assert quotes[0].instrument == "gold_18k"
    assert quotes[1].instrument == "usd"


def test_write_many_empty_list(tmp_path):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")

    store.write_many([])

    assert not store.file_path.exists()


def test_read_nonexistent_file(tmp_path):
    store = PriceJSONLStore(tmp_path / "missing.jsonl")

    assert store.read_all() == []


def test_preserves_decimal_precision(tmp_path):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")

    quote = PriceQuote(
        source_id="tgju",
        instrument="test",
        value=Decimal("123456789.123456789"),
        unit="IRR",
        source_url="https://www.tgju.org/",
        retrieved_at=datetime.now(timezone.utc),
    )

    store.write(quote)

    restored = store.read_all()[0]

    assert restored.value == Decimal("123456789.123456789")
    assert restored.value == quote.value


def test_preserves_source_updated_at(tmp_path):
    store = PriceJSONLStore(tmp_path / "prices.jsonl")

    quote = PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("251861000"),
        unit="IRR",
        source_url="https://www.tgju.org/profile/geram18",
        retrieved_at=datetime.now(timezone.utc),
        source_updated_at=datetime(2026, 12, 19, 14, 0, tzinfo=timezone.utc),
    )

    store.write(quote)

    restored = store.read_all()[0]

    assert restored.source_updated_at == quote.source_updated_at


def test_rejects_invalid_jsonl_record(tmp_path):
    file_path = tmp_path / "prices.jsonl"
    file_path.write_text("{invalid json}\n", encoding="utf-8")

    store = PriceJSONLStore(file_path)

    with pytest.raises(ValueError, match="line 1"):
        store.read_all()
