
from dataclasses import dataclass
from decimal import Decimal

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote


@dataclass(frozen=True, slots=True)
class NormalizedPrice:
    """A normalized price while preserving its original quote."""

    original_quote: PriceQuote
    value: Decimal
    unit: str
    conversion_factor: Decimal

    @property
    def original_value(self) -> Decimal:
        return self.original_quote.value

    @property
    def original_unit(self) -> str:
        return self.original_quote.unit


class UnitNormalizer:
    """Convert supported price units into the canonical IRR unit."""

    TARGET_UNIT = "IRR"

    CONVERSION_FACTORS = {
        "IRR": Decimal("1"),
        "IRT": Decimal("10"),
    }

    def normalize(self, quote: PriceQuote) -> NormalizedPrice:
        """Convert a price quote into the canonical unit."""

        factor = self.CONVERSION_FACTORS.get(quote.unit)

        if factor is None:
            raise ValueError(
                f"Unsupported price unit: {quote.unit}"
            )

        normalized_value = quote.value * factor

        return NormalizedPrice(
            original_quote=quote,
            value=normalized_value,
            unit=self.TARGET_UNIT,
            conversion_factor=factor,
        )
