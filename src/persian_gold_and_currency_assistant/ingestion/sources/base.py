from abc import ABC, abstractmethod
from collections.abc import Iterable

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage


class BaseSource(ABC):
    """Base interface for permission-controlled data sources."""

    source_id: str

    def __init__(self, approved_urls: Iterable[str] = ()) -> None:
        self._approved_urls = frozenset(approved_urls)

    @property
    def approved_urls(self) -> frozenset[str]:
        return self._approved_urls

    def fetch(self, url: str) -> FetchedPage:
        """Fetch a page only if its exact URL is approved."""

        if url not in self._approved_urls:
            raise PermissionError(
                f"URL is not approved for source '{self.source_id}': {url}"
            )

        page = self._fetch(url)

        if page.source_id != self.source_id:
            raise ValueError(
                f"Source ID mismatch: expected '{self.source_id}', "
                f"received '{page.source_id}'."
            )

        if page.requested_url != url:
            raise ValueError(
                "Fetched page URL does not match the requested URL."
            )

        return page

    @abstractmethod
    def _fetch(self, url: str) -> FetchedPage:
        """Implement source-specific retrieval."""
        raise NotImplementedError