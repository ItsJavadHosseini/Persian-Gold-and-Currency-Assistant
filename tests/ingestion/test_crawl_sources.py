from datetime import datetime, timezone

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import (
    CrawledDocument,
    FetchedPage,
)
from persian_gold_and_currency_assistant.ingestion.crawl_sources import (
    CrawlSources,
    SourceFetchError,
)
from persian_gold_and_currency_assistant.ingestion.sources.base import BaseSource


APPROVED_URL = "https://example.com/page"


class FakeSource(BaseSource):
    source_id = "fake"

    def __init__(self, status_code=200):
        super().__init__([APPROVED_URL])
        self.status_code = status_code

    def _fetch(self, url):
        return FetchedPage(
            source_id=self.source_id,
            requested_url=url,
            status_code=self.status_code,
            content_type="text/html",
            body=b"<html>test</html>",
            retrieved_at=datetime.now(timezone.utc),
        )


class FakeExtractor:
    def extract(self, page):
        return CrawledDocument(
            source_id=page.source_id,
            source_url=page.requested_url,
            canonical_url=page.requested_url,
            title="Test",
            content="Test content",
            content_type="text/html",
            retrieved_at=page.retrieved_at,
            content_hash="test-hash",
        )


def test_crawl_source_extracts_document():
    source = FakeSource()
    extractor = FakeExtractor()

    crawler = CrawlSources(extractor=extractor)

    documents = crawler.crawl_source(
        source=source,
        urls=[APPROVED_URL],
    )

    assert len(documents) == 1
    assert documents[0].source_id == "fake"
    assert documents[0].title == "Test"


def test_crawl_source_calls_storage_callback():
    stored_documents = []

    crawler = CrawlSources(
        extractor=FakeExtractor(),
        on_document=stored_documents.append,
    )

    crawler.crawl_source(
        source=FakeSource(),
        urls=[APPROVED_URL],
    )

    assert len(stored_documents) == 1


def test_crawl_source_rejects_http_error():
    crawler = CrawlSources(extractor=FakeExtractor())

    with pytest.raises(SourceFetchError):
        crawler.crawl_source(
            source=FakeSource(status_code=500),
            urls=[APPROVED_URL],
        )


def test_crawl_source_rejects_unapproved_url():
    crawler = CrawlSources(extractor=FakeExtractor())

    with pytest.raises(PermissionError):
        crawler.crawl_source(
            source=FakeSource(),
            urls=["https://example.com/unauthorized"],
        )