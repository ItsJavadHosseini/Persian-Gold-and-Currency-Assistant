from datetime import datetime, timezone

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage
from persian_gold_and_currency_assistant.ingestion.extractors.html_extractor import (
    HTMLExtractor,
)


def test_extracts_html_document():
    html = """
    <html>
        <head>
            <title>Gold Prices</title>
            <link rel="canonical" href="/gold">
        </head>
        <body>
            <script>ignore_me()</script>
            <main>
                <h1>Gold Market</h1>
                <p>Gold price: 2500000</p>
            </main>
        </body>
    </html>
    """

    page = FetchedPage(
        source_id="tgju",
        requested_url="https://example.com/page",
        status_code=200,
        content_type="text/html; charset=utf-8",
        body=html.encode("utf-8"),
        retrieved_at=datetime.now(timezone.utc),
    )

    document = HTMLExtractor().extract(page)

    assert document.source_id == "tgju"
    assert document.title == "Gold Prices"
    assert document.canonical_url == "https://example.com/gold"
    assert "Gold Market" in document.content
    assert "Gold price: 2500000" in document.content
    assert "ignore_me" not in document.content
    assert len(document.content_hash) == 64


def test_rejects_non_html_content():
    page = FetchedPage(
        source_id="tgju",
        requested_url="https://example.com/data.json",
        status_code=200,
        content_type="application/json",
        body=b'{"price": 100}',
        retrieved_at=datetime.now(timezone.utc),
    )

    extractor = HTMLExtractor()

    try:
        extractor.extract(page)
    except ValueError:
        pass
    else:
        raise AssertionError("Expected ValueError for non-HTML content")