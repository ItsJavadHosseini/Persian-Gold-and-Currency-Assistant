import re
from decimal import Decimal

from persian_gold_and_currency_assistant.calculations.calculator import (
    CalculationError,
    calculate_total,
    compare_prices,
    convert_amount,
)


class CalculationHandler:
    """Extract calculation inputs and execute deterministic calculations."""

    DIGIT_TRANSLATION = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789",
    )

    COMPARE_KEYWORDS = (
        "اختلاف",
        "تفاوت",
        "مقایسه",
    )

    CONVERT_KEYWORDS = (
        "چند دلار",
        "چند یورو",
        "چند واحد",
        "تبدیل",
        "چقدر ارز",
    )

    TOTAL_KEYWORDS = (
        "ارزش",
        "مجموع",
        "هزینه",
        "قیمت کل",
    )

    async def handle(self, message: str) -> dict[str, object]:
        """Identify the calculation type and execute it."""

        normalized = self._normalize_message(message)
        numbers = self._extract_numbers(normalized)

        try:
            if self._contains_keyword(
                normalized,
                self.COMPARE_KEYWORDS,
            ):
                return self._handle_comparison(numbers)

            if self._contains_keyword(
                normalized,
                self.CONVERT_KEYWORDS,
            ):
                return self._handle_conversion(numbers)

            if self._contains_keyword(
                normalized,
                self.TOTAL_KEYWORDS,
            ):
                return self._handle_total(numbers)

            return self._clarification(
                "نوع محاسبه مشخص نیست. لطفاً درخواست را واضح‌تر بیان کنید."
            )

        except CalculationError as exc:
            return self._clarification(str(exc))

    def _handle_total(
        self,
        numbers: list[Decimal],
    ) -> dict[str, object]:
        if len(numbers) != 2:
            return self._clarification(
                "برای محاسبه ارزش کل، وزن و قیمت هر واحد را مشخص کنید."
            )

        result = calculate_total(numbers[0], numbers[1])

        return {
            "message": f"ارزش کل برابر است با {result:,.2f}.",
            "data": {
                "status": "success",
                "calculation_type": "total",
                "quantity": str(numbers[0]),
                "unit_price": str(numbers[1]),
                "result": str(result),
            },
        }

    def _handle_conversion(
        self,
        numbers: list[Decimal],
    ) -> dict[str, object]:
        if len(numbers) != 2:
            return self._clarification(
                "برای تبدیل مبلغ، مبلغ اولیه و قیمت هر واحد را مشخص کنید."
            )

        result = convert_amount(numbers[0], numbers[1])

        return {
            "message": f"مقدار قابل خرید برابر است با {result:,.4f} واحد.",
            "data": {
                "status": "success",
                "calculation_type": "conversion",
                "amount": str(numbers[0]),
                "unit_price": str(numbers[1]),
                "result": str(result),
            },
        }

    def _handle_comparison(
        self,
        numbers: list[Decimal],
    ) -> dict[str, object]:
        if len(numbers) != 2:
            return self._clarification(
                "برای مقایسه، لطفاً دو قیمت را مشخص کنید."
            )

        result = compare_prices(numbers[0], numbers[1])

        return {
            "message": (
                f"اختلاف دو قیمت {result['difference']:,.2f} است. "
                f"درصد اختلاف نسبت به قیمت اول: "
                f"{result['percentage_difference']:.4f} درصد."
            ),
            "data": {
                "status": "success",
                "calculation_type": "comparison",
                "first_price": str(numbers[0]),
                "second_price": str(numbers[1]),
                "difference": str(result["difference"]),
                "percentage_difference": str(
                    result["percentage_difference"]
                ),
            },
        }

    @classmethod
    def _normalize_message(cls, message: str) -> str:
        """Normalize Persian digits and numeric separators."""

        normalized = message.translate(cls.DIGIT_TRANSLATION)

        normalized = normalized.replace(",", "")
        normalized = normalized.replace("٬", "")
        normalized = normalized.replace("٫", ".")

        return normalized.lower()

    @staticmethod
    def _extract_numbers(message: str) -> list[Decimal]:
        """Extract numeric values from the user message."""

        matches = re.findall(r"(?<![a-zA-Z])\d+(?:\.\d+)?", message)

        return [Decimal(value) for value in matches]

    @staticmethod
    def _contains_keyword(
        message: str,
        keywords: tuple[str, ...],
    ) -> bool:
        return any(keyword in message for keyword in keywords)

    @staticmethod
    def _clarification(message: str) -> dict[str, object]:
        return {
            "message": message,
            "data": {
                "status": "clarification_required",
            },
        }