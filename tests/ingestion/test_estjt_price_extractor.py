
from datetime import datetime, timezone
from decimal import Decimal

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage
from persian_gold_and_currency_assistant.ingestion.extractors.estjt_price_extractor import (
    EstjtPriceExtractor,
)


SOURCE_URL = "https://www.estjt.ir/price/"


def make_page(
    html: str,
    source_id: str = "estjt",
) -> FetchedPage:
    return FetchedPage(
        source_id=source_id,
        requested_url=SOURCE_URL,
        status_code=200,
        content_type="text/html; charset=UTF-8",
        body=html.encode("utf-8"),
        retrieved_at=datetime.now(timezone.utc),
    )


VALID_HTML = """
<html>
<body>
    <table>
        <tr>
            <th>نوع طلا</th>
            <th>نرخ فعلی</th>
            <th>بالاترین قیمت</th>
        </tr>
        <tr>
            <td>انس طلا</td>
            <td>$ ۳۶۵۸</td>
            <td>—</td>
        </tr>
        <tr>
            <td>طلای ۱۸ عیار</td>
            <td>۲۵٫۰۷۵٫۱۰۰</td>
            <td>—</td>
        </tr>
        <tr>
            <td>طلای ۲۴ عیار</td>
            <td>۳۳٫۴۳۰٫۰۰۰</td>
            <td>—</td>
        </tr>
    </table>
</body>
</html>
"""


def test_extract_18k_gold_price():
    extractor = EstjtPriceExtractor()
    page = make_page(VALID_HTML)

    quote = extractor.extract(page)

    assert quote.source_id == "estjt"
    assert quote.instrument == "gold_18k"
    assert quote.value == Decimal("25075100")
    assert quote.unit == "IRT"
    assert quote.raw_value == "۲۵٫۰۷۵٫۱۰۰"


def test_extract_metadata():
    extractor = EstjtPriceExtractor()
    page = make_page(VALID_HTML)

    quote = extractor.extract(page)

    assert quote.metadata["http_status"] == 200
    assert quote.metadata["content_type"] == "text/html; charset=UTF-8"
    assert quote.metadata["unit_status"] == "verified"
    assert quote.metadata["unit_confirmation"] == "user_confirmed"


def test_reject_wrong_source():
    extractor = EstjtPriceExtractor()
    page = make_page(VALID_HTML, source_id="tgju")

    with pytest.raises(ValueError, match="Expected source"):
        extractor.extract(page)


def test_reject_missing_gold_table():
    extractor = EstjtPriceExtractor()
    page = make_page("<html><body>No price table</body></html>")

    with pytest.raises(ValueError, match="gold price table"):
        extractor.extract(page)


def test_reject_missing_18k_gold_row():
    html = """
    <table>
        <tr>
            <th>نوع طلا</th>
            <th>نرخ فعلی</th>
        </tr>
        <tr>
            <td>انس طلا</td>
            <td>$ ۳۶۵۸</td>
        </tr>
    </table>
    """

    extractor = EstjtPriceExtractor()
    page = make_page(html)

    with pytest.raises(ValueError, match="18-karat gold price"):
        extractor.extract(page)


def test_reject_invalid_price():
    html = """
    <table>
        <tr>
            <th>نوع طلا</th>
            <th>نرخ فعلی</th>
        </tr>
        <tr>
            <td>طلای ۱۸ عیار</td>
            <td>نامشخص</td>
        </tr>
    </table>
    """

    extractor = EstjtPriceExtractor()
    page = make_page(html)

    with pytest.raises(ValueError, match="Invalid price value"):
        extractor.extract(page)
