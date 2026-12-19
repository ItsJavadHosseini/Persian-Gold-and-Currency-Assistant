
from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage
from persian_gold_and_currency_assistant.ingestion.extractors.tgju_price_extractor import (
    TGJUPriceExtractor,
)


GOLD_URL = "https://www.tgju.org/profile/geram18"
USD_URL = "https://www.tgju.org/profile/price_dollar_rl"

RETRIEVED_AT = datetime(
    2026, 12, 19, 14, 30,
    tzinfo=timezone.utc,
)


@pytest.fixture
def extractor():
    return TGJUPriceExtractor()


def make_page(
    *,
    url: str = GOLD_URL,
    source_id: str = "tgju",
    html: str = "",
    retrieved_at: datetime = RETRIEVED_AT,
) -> FetchedPage:
    return FetchedPage(
        source_id=source_id,
        requested_url=url,
        status_code=200,
        content_type="text/html; charset=utf-8",
        body=html.encode("utf-8"),
        retrieved_at=retrieved_at,
    )


def make_html(
    price: str = "251,861,000",
    updated_time: str | None = "۱۷:۴۱:۳۴",
) -> str:
    time_row = ""

    if updated_time is not None:
        time_row = f"""
            <tr>
                <td>زمان ثبت آخرین نرخ</td>
                <td>{updated_time}</td>
            </tr>
        """

    return f"""
    <html>
        <head>
            <title>TGJU Test</title>
        </head>
        <body>
            <div class="top-header-item-block-3">
                <span>ریال</span>
            </div>

            <table>
                <tbody>
                    <tr>
                        <td>نرخ فعلی</td>
                        <td>{price}</td>
                    </tr>
                    {time_row}
                </tbody>
            </table>
        </body>
    </html>
    """


# ---------------------------------------------------------
# Basic price extraction
# ---------------------------------------------------------


def test_extracts_gold_18k_price(extractor):
    page = make_page(html=make_html())

    quote = extractor.extract(page)

    assert quote.source_id == "tgju"
    assert quote.instrument == "gold_18k"
    assert quote.value == Decimal("251861000")
    assert quote.unit == "IRR"
    assert quote.source_url == GOLD_URL
    assert quote.retrieved_at == RETRIEVED_AT
    assert quote.raw_value == "251,861,000"
    assert quote.metadata["source_updated_time"] == "۱۷:۴۱:۳۴"


def test_extracts_usd_price(extractor):
    page = make_page(
        url=USD_URL,
        html=make_html(
            price="2,865,000",
            updated_time="۱۷:۴۷:۵۹",
        ),
    )

    quote = extractor.extract(page)

    assert quote.instrument == "usd"
    assert quote.value == Decimal("2865000")
    assert quote.unit == "IRR"
    assert quote.raw_value == "2,865,000"
    assert quote.metadata["source_updated_time"] == "۱۷:۴۷:۵۹"


# ---------------------------------------------------------
# Number normalization
# ---------------------------------------------------------


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("۲۵۱٬۸۶۱٬۰۰۰", "251861000"),
        ("251,861,000", "251861000"),
        ("۲۵۱ ۸۶۱ ۰۰۰", "251861000"),
        ("٢٥١٬٨٦١٬٠٠٠", "251861000"),
    ],
)
def test_normalizes_persian_and_arabic_digits(
    extractor,
    raw_value,
    expected,
):
    assert extractor._normalize_number(raw_value) == expected


# ---------------------------------------------------------
# Source and HTML validation
# ---------------------------------------------------------


def test_rejects_unsupported_url(extractor):
    page = make_page(
        url="https://www.tgju.org/profile/unsupported",
        html=make_html(),
    )

    with pytest.raises(ValueError, match="Unsupported TGJU price URL"):
        extractor.extract(page)


def test_rejects_non_tgju_source(extractor):
    page = make_page(
        source_id="estjt",
        html=make_html(),
    )

    with pytest.raises(ValueError, match="Expected source_id='tgju'"):
        extractor.extract(page)


def test_rejects_missing_current_price_row(extractor):
    html = """
    <html>
        <body>
            <div class="top-header-item-block-3">
                <span>ریال</span>
            </div>
            <table>
                <tr>
                    <td>نرخ روز گذشته</td>
                    <td>250,000,000</td>
                </tr>
            </table>
        </body>
    </html>
    """

    page = make_page(html=html)

    with pytest.raises(ValueError, match="Current price row was not found"):
        extractor.extract(page)


@pytest.mark.parametrize(
    "invalid_price",
    [
        "abc",
        "نامشخص",
        "0",
        "-100",
    ],
)
def test_rejects_invalid_or_non_positive_price(extractor, invalid_price):
    page = make_page(html=make_html(price=invalid_price))

    with pytest.raises(ValueError):
        extractor.extract(page)


def test_rejects_missing_currency_unit(extractor):
    html = """
    <html>
        <body>
            <table>
                <tr>
                    <td>نرخ فعلی</td>
                    <td>251,861,000</td>
                </tr>
            </table>
        </body>
    </html>
    """

    page = make_page(html=html)

    with pytest.raises(ValueError, match="currency unit information"):
        extractor.extract(page)


# ---------------------------------------------------------
# Metadata
# ---------------------------------------------------------


def test_extracts_quote_metadata(extractor):
    page = make_page(html=make_html())

    quote = extractor.extract(page)

    assert quote.metadata["http_status"] == 200
    assert quote.metadata["content_type"] == "text/html; charset=utf-8"


# ---------------------------------------------------------
# Source timestamp normalization
# ---------------------------------------------------------


def test_parses_persian_source_updated_time(extractor):
    page = make_page(
        html=make_html(updated_time="۱۷:۴۱:۳۴"),
    )

    quote = extractor.extract(page)

    expected = datetime(
        2026, 12, 19, 17, 41, 34,
        tzinfo=extractor.TEHRAN_TZ,
    )

    assert quote.source_updated_at == expected


def test_parses_arabic_source_updated_time(extractor):
    page = make_page(
        html=make_html(updated_time="١٧:٤١:٣٤"),
    )

    quote = extractor.extract(page)

    expected = datetime(
        2026, 12, 19, 17, 41, 34,
        tzinfo=extractor.TEHRAN_TZ,
    )

    assert quote.source_updated_at == expected


def test_source_updated_time_uses_tehran_timezone(extractor):
    page = make_page(html=make_html())

    quote = extractor.extract(page)

    assert quote.source_updated_at.tzinfo is not None
    assert quote.source_updated_at.utcoffset() == timedelta(
        hours=3,
        minutes=30,
    )


def test_source_updated_time_handles_previous_day(extractor):
    retrieved_at = datetime(
        2026, 12, 19, 20, 40,
        tzinfo=timezone.utc,
    )

    page = make_page(
        html=make_html(updated_time="۲۳:۵۰:۰۰"),
        retrieved_at=retrieved_at,
    )

    quote = extractor.extract(page)

    expected = datetime(
        2026, 12, 19, 23, 50,
        tzinfo=extractor.TEHRAN_TZ,
    )

    assert quote.source_updated_at == expected


def test_invalid_source_updated_time_returns_none(extractor):
    page = make_page(
        html=make_html(updated_time="زمان نامشخص"),
    )

    quote = extractor.extract(page)

    assert quote.source_updated_at is None
    assert quote.value == Decimal("251861000")


def test_missing_source_updated_time_returns_none(extractor):
    page = make_page(
        html=make_html(updated_time=None),
    )

    quote = extractor.extract(page)

    assert quote.source_updated_at is None
    assert quote.metadata["source_updated_time"] is None
