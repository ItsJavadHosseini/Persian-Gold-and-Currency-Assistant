from datetime import datetime, timedelta, timezone

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessResult,
    FreshnessStatus,
)


class FreshnessEvaluator:
    """Evaluate market price freshness using source update timestamps."""

    def __init__(
        self,
        max_age: timedelta = timedelta(minutes=5),
    ) -> None:
        if max_age <= timedelta(0):
            raise ValueError("max_age must be positive")

        self.max_age = max_age

    def evaluate(
        self,
        quote: PriceQuote,
        now: datetime | None = None,
    ) -> FreshnessResult:
        """Evaluate the freshness of a price quote."""

        checked_at = now or datetime.now(timezone.utc)

        if not self._is_timezone_aware(checked_at):
            raise ValueError("now must be timezone-aware")

        source_updated_at = quote.source_updated_at

        if source_updated_at is None:
            return self._unknown_result(
                checked_at=checked_at,
                source_updated_at=None,
                reason="Source update timestamp is unavailable",
            )

        if not self._is_timezone_aware(source_updated_at):
            return self._unknown_result(
                checked_at=checked_at,
                source_updated_at=source_updated_at,
                reason="Source update timestamp is not timezone-aware",
            )

        age = checked_at - source_updated_at

        if age < timedelta(0):
            return self._unknown_result(
                checked_at=checked_at,
                source_updated_at=source_updated_at,
                reason="Source update timestamp is in the future",
            )

        status = (
            FreshnessStatus.FRESH
            if age <= self.max_age
            else FreshnessStatus.STALE
        )

        return FreshnessResult(
            status=status,
            checked_at=checked_at,
            source_updated_at=source_updated_at,
            age=age,
            max_age=self.max_age,
            reason=None,
        )

    def _unknown_result(
        self,
        checked_at: datetime,
        source_updated_at: datetime | None,
        reason: str,
    ) -> FreshnessResult:
        """Build a result when freshness cannot be determined."""

        return FreshnessResult(
            status=FreshnessStatus.UNKNOWN,
            checked_at=checked_at,
            source_updated_at=source_updated_at,
            age=None,
            max_age=self.max_age,
            reason=reason,
        )

    @staticmethod
    def _is_timezone_aware(value: datetime) -> bool:
        """Return whether a datetime has a valid timezone offset."""

        return value.tzinfo is not None and value.utcoffset() is not None