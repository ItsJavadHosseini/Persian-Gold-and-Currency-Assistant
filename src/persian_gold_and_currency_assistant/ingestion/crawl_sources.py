from collections.abc import Callable, Iterable, Mapping
from typing import Protocol

from persian_gold_and_currency_assistant.ingestion.contracts import (
    CrawledDocument,
    FetchedPage,
)
from persian_gold_and_currency_assistant.ingestion.sources.base import BaseSource


class DocumentExtractor(Protocol):
    """Contract for converting fetched pages into documents."""

    def extract(self, page: FetchedPage) -> CrawledDocument:
        ...


class SourceFetchError(Exception):
    """Raised when a source returns an unsuccessful HTTP response."""

    def __init__(self, source_id: str, url: str, status_code: int) -> None:
        self.source_id = source_id
        self.url = url
        self.status_code = status_code

        super().__init__(
            f"Source '{source_id}' returned HTTP {status_code} "
            f"for URL: {url}"
        )


class CrawlSources:
    """Coordinate fetching, extraction, and optional document persistence."""

    def __init__(
        self,
        extractor: DocumentExtractor,
        on_document: Callable[[CrawledDocument], None] | None = None,
    ) -> None:
        self.extractor = extractor
        self.on_document = on_document

    def crawl_source(
        self,
        source: BaseSource,
        urls: Iterable[str],
    ) -> list[CrawledDocument]:
        """Crawl approved URLs from a single source."""

        documents: list[CrawledDocument] = []

        for url in urls:
            page = source.fetch(url)

            if not 200 <= page.status_code < 300:
                raise SourceFetchError(
                    source_id=source.source_id,
                    url=url,
                    status_code=page.status_code,
                )

            document = self.extractor.extract(page)

            if document.source_id != source.source_id:
                raise ValueError(
                    "Extracted document source_id does not match "
                    f"the source '{source.source_id}'."
                )

            if document.source_url != url:
                raise ValueError(
                    "Extracted document source_url does not match "
                    "the requested URL."
                )

            if self.on_document is not None:
                self.on_document(document)

            documents.append(document)

        return documents

    def crawl_sources(
        self,
        sources: Mapping[BaseSource, Iterable[str]],
    ) -> list[CrawledDocument]:
        """Crawl multiple sources sequentially."""

        documents: list[CrawledDocument] = []

        for source, urls in sources.items():
            source_documents = self.crawl_source(source, urls)
            documents.extend(source_documents)

        return documents