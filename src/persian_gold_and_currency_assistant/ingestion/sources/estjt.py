from datetime import datetime, timezone
from typing import ClassVar
from urllib.error import HTTPError
from urllib.request import (
    HTTPRedirectHandler,
    Request,
    build_opener,
)

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage
from persian_gold_and_currency_assistant.ingestion.sources.base import BaseSource


class _NoRedirectHandler(HTTPRedirectHandler):
    """Prevent automatic redirects to unapproved URLs."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class EstjtSource(BaseSource):
    """Data source adapter for Estjt."""

    source_id: ClassVar[str] = "estjt"

    def __init__(
        self,
        approved_urls: tuple[str, ...] | list[str],
        timeout: float = 15.0,
        user_agent: str = "PersianGoldCurrencyAssistant/0.1",
    ) -> None:
        super().__init__(approved_urls=approved_urls)

        if timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        self.timeout = timeout
        self.user_agent = user_agent
        self._opener = build_opener(_NoRedirectHandler())

    def _fetch(self, url: str) -> FetchedPage:
        """Retrieve a raw page from an approved Estjt URL."""

        request = Request(
            url=url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml",
            },
            method="GET",
        )

        retrieved_at = datetime.now(timezone.utc)

        try:
            with self._opener.open(
                request,
                timeout=self.timeout,
            ) as response:
                return FetchedPage(
                    source_id=self.source_id,
                    requested_url=url,
                    status_code=response.status,
                    content_type=response.headers.get(
                        "Content-Type", ""
                    ),
                    body=response.read(),
                    retrieved_at=retrieved_at,
                )

        except HTTPError as error:
            return FetchedPage(
                source_id=self.source_id,
                requested_url=url,
                status_code=error.code,
                content_type=error.headers.get(
                    "Content-Type", ""
                ),
                body=error.read(),
                retrieved_at=retrieved_at,
            )