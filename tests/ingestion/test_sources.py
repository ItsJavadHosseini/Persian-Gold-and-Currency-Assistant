from datetime import datetime, timezone

import pytest

from persian_gold_and_currency_assistant.ingestion.contracts import FetchedPage
from persian_gold_and_currency_assistant.ingestion.sources.base import BaseSource
from persian_gold_and_currency_assistant.ingestion.sources.tgju import TGJUSource
from persian_gold_and_currency_assistant.ingestion.sources.estjt import EstjtSource
from urllib.error import URLError

APPROVED_URL = "https://example.com/data"


class FakeSource(BaseSource):
    source_id = "fake"

    def _fetch(self, url: str) -> FetchedPage:
        return FetchedPage(
            source_id=self.source_id,
            requested_url=url,
            status_code=200,
            content_type="text/html",
            body=b"<html>test</html>",
            retrieved_at=datetime.now(timezone.utc),
        )


class FakeResponse:
    status = 200
    headers = {"Content-Type": "text/html; charset=utf-8"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return None

    def read(self):
        return b"<html>test</html>"


class FakeOpener:
    def open(self, request, timeout):
        return FakeResponse()


def test_source_rejects_unapproved_url():
    source = FakeSource(approved_urls=[APPROVED_URL])

    with pytest.raises(PermissionError):
        source.fetch("https://example.com/other")


def test_source_accepts_approved_url():
    source = FakeSource(approved_urls=[APPROVED_URL])

    page = source.fetch(APPROVED_URL)

    assert page.source_id == "fake"
    assert page.requested_url == APPROVED_URL
    assert page.status_code == 200


@pytest.mark.parametrize(
    "source_class",
    [TGJUSource, EstjtSource],
)
def test_source_adapter_fetches_approved_url(source_class):
    source = source_class(approved_urls=[APPROVED_URL])
    source._opener = FakeOpener()

    page = source.fetch(APPROVED_URL)

    assert page.source_id == source.source_id
    assert page.requested_url == APPROVED_URL
    assert page.status_code == 200
    assert page.body == b"<html>test</html>"


def test_tgju_source_retries_temporary_network_error(monkeypatch):
    class RetryOpener:
        def __init__(self):
            self.calls = 0

        def open(self, request, timeout):
            self.calls += 1

            if self.calls == 1:
                raise URLError(TimeoutError("timed out"))

            return FakeResponse()

    source = TGJUSource(
        approved_urls=[APPROVED_URL],
        max_attempts=3,
    )

    opener = RetryOpener()
    source._opener = opener

    sleep_calls = []
    monkeypatch.setattr(
        "persian_gold_and_currency_assistant.ingestion.sources.tgju.time.sleep",
        lambda seconds: sleep_calls.append(seconds),
    )

    page = source.fetch(APPROVED_URL)

    assert page.status_code == 200
    assert page.body == b"<html>test</html>"
    assert opener.calls == 2
    assert sleep_calls == [1]