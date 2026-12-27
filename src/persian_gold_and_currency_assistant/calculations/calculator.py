from decimal import Decimal, InvalidOperation


class CalculationError(ValueError):
    """Raised when a calculation receives invalid inputs."""


def _to_decimal(value: Decimal | str | int) -> Decimal:
    """Convert an input into a validated Decimal."""

    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise CalculationError(f"Invalid numeric value: {value}") from None

    if not result.is_finite():
        raise CalculationError("Numeric values must be finite.")

    return result


def calculate_total(
    quantity: Decimal | str | int,
    unit_price: Decimal | str | int,
) -> Decimal:
    """Calculate total value from quantity and unit price."""

    quantity_value = _to_decimal(quantity)
    price_value = _to_decimal(unit_price)

    if quantity_value <= 0 or price_value < 0:
        raise CalculationError(
            "Quantity must be positive and price cannot be negative."
        )

    return quantity_value * price_value


def convert_amount(
    amount: Decimal | str | int,
    unit_price: Decimal | str | int,
) -> Decimal:
    """Calculate how many units can be purchased with an amount."""

    amount_value = _to_decimal(amount)
    price_value = _to_decimal(unit_price)

    if amount_value < 0:
        raise CalculationError("Amount cannot be negative.")

    if price_value <= 0:
        raise CalculationError("Unit price must be positive.")

    return amount_value / price_value


def compare_prices(
    first_price: Decimal | str | int,
    second_price: Decimal | str | int,
) -> dict[str, Decimal]:
    """Calculate absolute and percentage difference between prices."""

    first = _to_decimal(first_price)
    second = _to_decimal(second_price)

    if first <= 0 or second <= 0:
        raise CalculationError("Prices must be positive.")

    difference = abs(first - second)
    percentage = (difference / first) * Decimal("100")

    return {
        "difference": difference,
        "percentage_difference": percentage,
    }
