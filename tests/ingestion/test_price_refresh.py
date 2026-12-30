from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from persian_gold_and_currency_assistant.ingestion.price_refresh import (
    PriceRefreshJob,
    PriceRefreshService,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
)


def make_result():
    return SimpleNamespace(
        quote=SimpleNamespace(
            value="250000000",
            unit="IRR",
        ),
        validation=SimpleNamespace(
            warnings=[],
        ),
        normalized_price=SimpleNamespace(
            value="250000000",
            unit="IRR",
        ),
    )


def test_refresh_executes_all_jobs():
    first_service = Mock(spec=PriceService)
    second_service = Mock(spec=PriceService)

    first_service.get_quote_with_validation.return_value = make_result()
    second_service.get_quote_with_validation.return_value = make_result()

    service = PriceRefreshService(
        [
            PriceRefreshJob("First", first_service, "https://example.com/1"),
            PriceRefreshJob("Second", second_service, "https://example.com/2"),
        ]
    )

    report = service.refresh()

    assert report.succeeded == 2
    assert report.failed == 0
    assert report.is_successful is True

    first_service.get_quote_with_validation.assert_called_once_with(
        "https://example.com/1"
    )
    second_service.get_quote_with_validation.assert_called_once_with(
        "https://example.com/2"
    )


def test_refresh_continues_after_one_job_fails():
    failed_service = Mock(spec=PriceService)
    successful_service = Mock(spec=PriceService)

    failed_service.get_quote_with_validation.side_effect = RuntimeError(
        "Source unavailable"
    )
    successful_service.get_quote_with_validation.return_value = make_result()

    service = PriceRefreshService(
        [
            PriceRefreshJob(
                "Failed source",
                failed_service,
                "https://example.com/1",
            ),
            PriceRefreshJob(
                "Successful source",
                successful_service,
                "https://example.com/2",
            ),
        ]
    )

    report = service.refresh()

    assert report.succeeded == 1
    assert report.failed == 1
    assert report.is_successful is False

    assert report.items[0].success is False
    assert "Source unavailable" in report.items[0].error

    assert report.items[1].success is True
    successful_service.get_quote_with_validation.assert_called_once()


def test_refresh_rejects_empty_jobs():
    with pytest.raises(ValueError, match="At least one"):
        PriceRefreshService([])