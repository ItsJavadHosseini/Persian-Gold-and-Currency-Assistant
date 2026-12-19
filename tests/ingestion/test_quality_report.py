from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

import pytest

from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    UnitNormalizer,
)
from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceServiceResult,
    PriceValidationError,
)
from persian_gold_and_currency_assistant.ingestion.quality_report import (
    PriceQualityRecord,
    QualityReportBuilder,
)
from persian_gold_and_currency_assistant.ingestion.validators.price_validator import (
    ValidationResult,
)
def make_service_result(warnings=None, source_updated_at=None):
    quote = PriceQuote(
        source_id="tgju",
        instrument="gold_18k",
        value=Decimal("251861000"),
        unit="IRR",
        source_url="https://www.tgju.org/",
        retrieved_at=datetime(
            2026, 12, 19, 12, 0, tzinfo=timezone.utc
        ),
        source_updated_at=source_updated_at,
    )

    return PriceServiceResult(
        quote=quote,
        validation=ValidationResult(
            is_valid=True,
            warnings=warnings or (),
        ),
        normalized_price=UnitNormalizer().normalize(quote),
    )
def test_success_record_contains_quote_information():
    result = make_service_result()

    record = PriceQualityRecord.from_success(
        result,
        duration_seconds=1.5,
    )

    assert record.source_id == "tgju"
    assert record.instrument == "gold_18k"
    assert record.status == "success"
    assert record.value == "251861000"
    assert record.unit == "IRR"
    assert record.duration_seconds == 1.5


def test_success_record_preserves_warnings():
    result = make_service_result(
        warnings=("Source update timestamp is unavailable.",)
    )

    record = PriceQualityRecord.from_success(result, 0.5)

    assert len(record.warnings) == 1
    assert record.errors == ()


def test_failure_record_contains_exception_information():
    error = RuntimeError("Connection timed out")

    record = PriceQualityRecord.from_failure(
        source_id="tgju",
        instrument="gold_18k",
        error=error,
        duration_seconds=10.0,
    )

    assert record.status == "failed"
    assert record.error_type == "RuntimeError"
    assert record.error_message == "Connection timed out"


def test_failure_record_preserves_validation_errors():
    validation_result = ValidationResult(
        is_valid=False,
        errors=("Price value must be finite and greater than zero.",),
    )
    error = PriceValidationError(validation_result)

    record = PriceQualityRecord.from_failure(
        "tgju",
        "gold_18k",
        error,
        0.2,
    )

    assert record.errors == validation_result.errors


def test_builder_creates_aggregated_report():
    builder = QualityReportBuilder(
        started_at=datetime(2026, 12, 19, 10, 0, tzinfo=timezone.utc)
    )

    builder.add_success(
        make_service_result(
            warnings=("Source update timestamp is unavailable.",)
        ),
        1.0,
    )
    builder.add_failure(
        "tgju",
        "usd",
        RuntimeError("Connection timed out"),
        10.0,
    )

    report = builder.build(
        completed_at=datetime(2026, 12, 19, 10, 1, tzinfo=timezone.utc)
    )

    assert report.total == 2
    assert report.successful == 1
    assert report.failed == 1
    assert report.warning_count == 1
    assert report.error_count == 0
    assert report.duration_seconds == 60.0


def test_report_writes_valid_json(tmp_path):
    builder = QualityReportBuilder()
    builder.add_success(make_service_result(), 0.5)

    report = builder.build()
    output_path = tmp_path / "reports" / "quality.json"

    report.write_json(output_path)

    data = json.loads(output_path.read_text(encoding="utf-8"))

    assert data["summary"]["total"] == 1
    assert data["summary"]["successful"] == 1
    assert data["records"][0]["instrument"] == "gold_18k"


def test_record_rejects_invalid_status():
    with pytest.raises(ValueError, match="status"):
        PriceQualityRecord(
            source_id="tgju",
            instrument="gold_18k",
            status="unknown",
        )


def test_report_rejects_invalid_time_range():
    start = datetime.now(timezone.utc)
    builder = QualityReportBuilder(started_at=start)

    with pytest.raises(ValueError, match="completed_at"):
        builder.build(completed_at=start - timedelta(seconds=1))

def test_success_record_contains_source_updated_at():
    source_updated_at = datetime(
        2026, 12, 19, 11, 55, tzinfo=timezone.utc
    )

    result = make_service_result(
        source_updated_at=source_updated_at
    )

    record = PriceQualityRecord.from_success(result, 0.5)

    assert record.source_updated_at == source_updated_at.isoformat()


def test_success_record_uses_none_when_source_timestamp_is_missing():
    result = make_service_result()

    record = PriceQualityRecord.from_success(result, 0.5)

    assert record.source_updated_at is None


def test_report_json_contains_source_updated_at(tmp_path):
    source_updated_at = datetime(
        2026, 12, 19, 11, 55, tzinfo=timezone.utc
    )

    builder = QualityReportBuilder()
    builder.add_success(
        make_service_result(
            source_updated_at=source_updated_at
        ),
        0.5,
    )

    report = builder.build()
    output_path = tmp_path / "quality.json"

    report.write_json(output_path)

    data = json.loads(output_path.read_text(encoding="utf-8"))

    assert (
        data["records"][0]["source_updated_at"]
        == source_updated_at.isoformat()
    )
