
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Result of validating a price quote."""

    is_valid: bool
    errors: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


@dataclass(slots=True)
class PriceQuoteValidator:
    """Validate the quality and usability of a price quote."""

    max_age: timedelta = field(
        default_factory=lambda: timedelta(minutes=5)
    )
    max_source_age: timedelta = field(
        default_factory=lambda: timedelta(minutes=5)
    )

    def __post_init__(self) -> None:
        if self.max_age.total_seconds() <= 0:
            raise ValueError("max_age must be greater than zero.")

        if self.max_source_age.total_seconds() <= 0:
            raise ValueError("max_source_age must be greater than zero.")

    def validate(
        self,
        quote: PriceQuote,
        now: datetime | None = None,
    ) -> ValidationResult:
        """Validate a quote without modifying it."""

        errors: list[str] = []
        warnings: list[str] = []

        current_time = now or datetime.now(timezone.utc)

        # Validate the reference time.
        if current_time.tzinfo is None or current_time.utcoffset() is None:
            raise ValueError("now must be timezone-aware.")

        # Validate retrieval freshness.
        if (
            quote.retrieved_at.tzinfo is None
            or quote.retrieved_at.utcoffset() is None
        ):
            errors.append("retrieved_at must be timezone-aware.")
        else:
            retrieval_age = current_time - quote.retrieved_at

            if retrieval_age < timedelta(0):
                errors.append("retrieved_at cannot be in the future.")
            elif retrieval_age > self.max_age:
                warnings.append(
    f"Quote is stale: age is {retrieval_age}, "
    f"maximum allowed age is {self.max_age}."
)

        # Validate source freshness.
        if quote.source_updated_at is None:
            warnings.append("Source update timestamp is unavailable.")

        elif (
            quote.source_updated_at.tzinfo is None
            or quote.source_updated_at.utcoffset() is None
        ):
            errors.append(
                "source_updated_at must be timezone-aware."
            )

        else:
            source_age = current_time - quote.source_updated_at

            if source_age < timedelta(0):
                errors.append(
                    "source_updated_at cannot be in the future."
                )
            elif source_age > self.max_source_age:
                warnings.append(
                    f"Source data is stale: age is {source_age}, "
                    f"maximum allowed age is {self.max_source_age}."
                )

        # Validate the currency unit.
        if quote.unit.strip().upper() == "UNKNOWN":
            warnings.append(
                "Price unit is unknown; cross-source comparison is unsafe."
            )

        # Validate the numeric value defensively.
        if not quote.value.is_finite() or quote.value <= 0:
            errors.append(
                "Price value must be finite and greater than zero."
            )

        return ValidationResult(
            is_valid=not errors,
            errors=tuple(errors),
            warnings=tuple(warnings),
        )
