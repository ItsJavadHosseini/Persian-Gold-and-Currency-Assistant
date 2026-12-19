import socket
import time
from datetime import datetime, timezone
from typing import ClassVar
from urllib.error import HTTPError, URLError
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


class TGJUSource(BaseSource):
    """Data source adapter for TGJU."""

    source_id: ClassVar[str] = "tgju"

    def __init__(
        self,
        approved_urls: tuple[str, ...] | list[str],
        timeout: float = 15.0,
        user_agent: str = "PersianGoldCurrencyAssistant/0.1",
        max_attempts: int = 3,
    ) -> None:
        super().__init__(approved_urls=approved_urls)

        if timeout <= 0:
            raise ValueError("Timeout must be greater than zero.")

        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1.")

        self.timeout = timeout
        self.user_agent = user_agent
        self.max_attempts = max_attempts
        self._opener = build_opener(_NoRedirectHandler())

    @staticmethod
    def _is_retryable_network_error(error: URLError) -> bool:
        """Return whether a URL error represents a temporary network failure."""

        return isinstance(
            error.reason,
            (TimeoutError, socket.timeout, ConnectionError),
        )

    @staticmethod
    def _is_retryable_http_error(error: HTTPError) -> bool:
        """Retry rate limits and temporary server-side failures."""

        return error.code == 429 or 500 <= error.code < 600

    def _fetch(self, url: str) -> FetchedPage:
        """Retrieve a raw page, retrying temporary failures."""

        request = Request(
            url=url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml",
            },
            method="GET",
        )

        for attempt in range(self.max_attempts):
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
                should_retry = self._is_retryable_http_error(error)

                if should_retry and attempt < self.max_attempts - 1:
                    error.close()
                    time.sleep(2**attempt)
                    continue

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

            except URLError as error:
                if (
                    self._is_retryable_network_error(error)
                    and attempt < self.max_attempts - 1
                ):
                    time.sleep(2**attempt)
                    continue

                raise

            except (TimeoutError, socket.timeout, ConnectionError):
                if attempt < self.max_attempts - 1:
                    time.sleep(2**attempt)
                    continue

                raise

        raise RuntimeError("TGJU request failed unexpectedly.")