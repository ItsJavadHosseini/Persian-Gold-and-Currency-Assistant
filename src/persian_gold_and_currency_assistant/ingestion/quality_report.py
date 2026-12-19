import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceServiceResult,
    PriceValidationError,
)


@dataclass(frozen=True, slots=True)
class PriceQualityRecord:
    """Quality information for one price retrieval attempt."""

    source_id: str
    instrument: str
    status: str
    value: str | None = None
    unit: str | None = None
    retrieved_at: str | None = None
    source_updated_at: str | None = None
    warnings: tuple[str, ...] = ()
    errors: tuple[str, ...] = ()
    error_type: str | None = None
    error_message: str | None = None
    duration_seconds: float = 0.0

    def __post_init__(self) -> None:
        if self.status not in {"success", "failed"}:
            raise ValueError("status must be 'success' or 'failed'.")

        if self.duration_seconds < 0:
            raise ValueError("duration_seconds cannot be negative.")

    @classmethod
    def from_success(
        cls,
        result: PriceServiceResult,
        duration_seconds: float,
    ) -> "PriceQualityRecord":
        """Create a quality record from a successful service result."""

        quote = result.quote

        return cls(
            source_id=quote.source_id,
            instrument=quote.instrument,
            status="success",
            value=str(quote.value),
            unit=quote.unit,
            retrieved_at=quote.retrieved_at.isoformat(),
            source_updated_at=(
    quote.source_updated_at.isoformat()
    if quote.source_updated_at is not None
    else None
),
            warnings=result.validation.warnings,
            duration_seconds=duration_seconds,
        )

    @classmethod
    def from_failure(
        cls,
        source_id: str,
        instrument: str,
        error: Exception,
        duration_seconds: float,
    ) -> "PriceQualityRecord":
        """Create a quality record from a failed retrieval attempt."""

        errors: tuple[str, ...] = ()

        if isinstance(error, PriceValidationError):
            errors = error.result.errors

        return cls(
            source_id=source_id,
            instrument=instrument,
            status="failed",
            errors=errors,
            error_type=type(error).__name__,
            error_message=str(error),
            duration_seconds=duration_seconds,
        )


@dataclass(frozen=True, slots=True)
class PriceQualityReport:
    """Aggregated quality report for a price ingestion run."""

    started_at: datetime
    completed_at: datetime
    records: tuple[PriceQualityRecord, ...]

    @property
    def total(self) -> int:
        return len(self.records)

    @property
    def successful(self) -> int:
        return sum(record.status == "success" for record in self.records)

    @property
    def failed(self) -> int:
        return sum(record.status == "failed" for record in self.records)

    @property
    def warning_count(self) -> int:
        return sum(len(record.warnings) for record in self.records)

    @property
    def error_count(self) -> int:
        return sum(len(record.errors) for record in self.records)

    @property
    def duration_seconds(self) -> float:
        return (self.completed_at - self.started_at).total_seconds()

    def to_dict(self) -> dict[str, Any]:
        """Convert the report to a JSON-compatible dictionary."""

        return {
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat(),
            "duration_seconds": self.duration_seconds,
            "summary": {
                "total": self.total,
                "successful": self.successful,
                "failed": self.failed,
                "warning_count": self.warning_count,
                "error_count": self.error_count,
            },
            "records": [
                {
                    "source_id": record.source_id,
                    "instrument": record.instrument,
                    "status": record.status,
                    "value": record.value,
                    "unit": record.unit,
                    "retrieved_at": record.retrieved_at,
                    "source_updated_at": record.source_updated_at,
                    "warnings": list(record.warnings),
                    "errors": list(record.errors),
                    "error_type": record.error_type,
                    "error_message": record.error_message,
                    "duration_seconds": record.duration_seconds,
                }
                for record in self.records
            ],
        }

    def write_json(self, path: Path) -> None:
        """Write the report to a JSON file."""

        path.parent.mkdir(parents=True, exist_ok=True)

        with path.open("w", encoding="utf-8") as file:
            json.dump(
                self.to_dict(),
                file,
                ensure_ascii=False,
                indent=2,
            )


@dataclass(slots=True)
class QualityReportBuilder:
    """Collect retrieval results and build a quality report."""

    started_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    _records: list[PriceQualityRecord] = field(default_factory=list)

    def add_success(
        self,
        result: PriceServiceResult,
        duration_seconds: float,
    ) -> None:
        self._records.append(
            PriceQualityRecord.from_success(
                result,
                duration_seconds,
            )
        )

    def add_failure(
        self,
        source_id: str,
        instrument: str,
        error: Exception,
        duration_seconds: float,
    ) -> None:
        self._records.append(
            PriceQualityRecord.from_failure(
                source_id,
                instrument,
                error,
                duration_seconds,
            )
        )

    def build(
        self,
        completed_at: datetime | None = None,
    ) -> PriceQualityReport:
        """Build an immutable report snapshot."""

        end_time = completed_at or datetime.now(timezone.utc)

        if end_time < self.started_at:
            raise ValueError("completed_at cannot be before started_at.")

        return PriceQualityReport(
            started_at=self.started_at,
            completed_at=end_time,
            records=tuple(self._records),
        )