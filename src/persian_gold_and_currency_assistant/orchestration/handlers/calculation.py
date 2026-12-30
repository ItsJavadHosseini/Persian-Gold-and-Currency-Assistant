import re
from decimal import Decimal

from persian_gold_and_currency_assistant.calculations.calculator import (
    CalculationError,
    calculate_total,
    compare_prices,
    convert_amount,
)
from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


class CalculationHandler:
    """Extract calculation inputs and execute deterministic calculations."""

    DIGIT_TRANSLATION = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789",
    )

    COMPARE_KEYWORDS = ("اختلاف", "تفاوت", "مقایسه")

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
        "چقدر می‌شود",
        "چقدر میشود",
        "چقدر می شود",
        "حساب کن",
        "محاسبه کن",
    )

    QUANTITY_PATTERN = re.compile(
        r"(?P<quantity>\d+(?:\.\d+)?)\s*"
        r"(?P<unit>کیلوگرم|کیلو\s*گرم|کیلو|گرم)"
    )

    def __init__(
        self,
        market_data_service: MarketDataService | None = None,
    ) -> None:
        self.market_data_service = market_data_service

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

            if (
                self._contains_keyword(normalized, self.TOTAL_KEYWORDS)
                or "چند گرم" in normalized
            ):
                return await self._handle_total(numbers, normalized)

            return self._clarification(
                "نوع محاسبه مشخص نیست. لطفاً درخواست را واضح‌تر بیان کنید."
            )

        except CalculationError as exc:
            return self._clarification(str(exc))

    async def _handle_total(
        self,
        numbers: list[Decimal],
        normalized: str,
    ) -> dict[str, object]:
        quantity_match = self.QUANTITY_PATTERN.search(normalized)

        if quantity_match is None:
            return self._clarification(
                "برای محاسبه ارزش کل، وزن و قیمت طلا را مشخص کنید. "
                "وزن باید با واحد گرم یا کیلوگرم باشد."
            )
        quantity = Decimal(quantity_match.group("quantity"))
        unit = quantity_match.group("unit").replace(" ", "")

        if unit in {"کیلو", "کیلوگرم"}:
            quantity *= Decimal("1000")

        if len(numbers) == 1:
            return self._calculate_with_market_price(quantity)

        if len(numbers) != 2:
            return self._clarification(
                "برای محاسبه، وزن و قیمت هر گرم را مشخص کنید."
            )

        # Use the other number as the manually supplied unit price.
        unit_price = next(
            (
                number
                for number in numbers
                if number != Decimal(quantity_match.group("quantity"))
            ),
            None,
        )

        if unit_price is None:
            return self._clarification(
                "قیمت هر گرم طلا مشخص نیست."
            )

        result = calculate_total(quantity, unit_price)

        return {
            "message": f"ارزش کل برابر است با {result:,.2f} تومان.",
            "data": {
                "status": "success",
                "calculation_type": "total",
                "quantity": str(quantity),
                "unit": "gram",
                "unit_price": str(unit_price),
                "price_unit": "IRT",
                "result": str(result),
                "result_unit": "IRT",
                "price_source": "user_input",
            },
        }

    def _calculate_with_market_price(
        self,
        quantity: Decimal,
    ) -> dict[str, object]:
        """Calculate a total using the latest available 18k gold price."""

        if self.market_data_service is None:
            return self._data_unavailable(
                "سرویس قیمت بازار برای محاسبه در دسترس نیست."
            )

        try:
            market_data = self.market_data_service.get_latest("gold_18k")
        except Exception:
            return self._data_unavailable(
                "دریافت قیمت طلا از سرویس بازار با خطا مواجه شد."
            )

        if market_data is None or not market_data.quotes:
            return self._data_unavailable(
                "قیمت معتبری برای طلای ۱۸ عیار در منابع بازار پیدا نشد."
            )

        # Prefer fresh quotes; otherwise use the most recently retrieved quote.
        selected_quote = max(
            market_data.quotes,
            key=lambda item: (
                item.freshness.status == FreshnessStatus.FRESH,
                item.quote.retrieved_at,
            ),
        )

        # Market data is normalized to IRR; the calculation uses IRT (toman).
        unit_price_toman = (
            selected_quote.normalized_price.value / Decimal("10")
        )

        result = calculate_total(quantity, unit_price_toman)

        freshness_status = selected_quote.freshness.status.value
        warning = None

        if selected_quote.freshness.status != FreshnessStatus.FRESH:
            warning = (
                "هشدار: قیمت انتخاب‌شده تازه نیست یا زمان به‌روزرسانی "
                "منبع مشخص نیست. نتیجه صرفاً بر اساس آخرین داده ذخیره‌شده است."
            )

        message = (
            f"ارزش تقریبی {quantity:,.2f} گرم طلای ۱۸ عیار "
            f"بر اساس قیمت هر گرم {unit_price_toman:,.0f} تومان، "
            f"برابر با {result:,.0f} تومان است."
        )

        if warning:
            message += f" {warning}"

        return {
            "message": message,
            "data": {
                "status": "success",
                "calculation_type": "total",
                "quantity": str(quantity),
                "unit": "gram",
                "unit_price": str(unit_price_toman),
                "price_unit": "IRT",
                "result": str(result),
                "result_unit": "IRT",
                "price_source": selected_quote.quote.source_id,
                "source_url": selected_quote.quote.source_url,
                "retrieved_at": selected_quote.quote.retrieved_at.isoformat(),
                "source_updated_at": (
                    selected_quote.quote.source_updated_at.isoformat()
                    if selected_quote.quote.source_updated_at
                    else None
                ),
                "freshness": freshness_status,
                "warning": warning,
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
        """Normalize Persian digits and Persian numeric expressions."""

        normalized = message.translate(cls.DIGIT_TRANSLATION)
        normalized = normalized.replace(",", "")
        normalized = normalized.replace("٬", "")
        normalized = normalized.replace("٫", ".")

        million_pattern = re.compile(
            r"(\d+(?:\.\d+)?)\s*میلیون"
            r"(?:\s*و\s*(\d+(?:\.\d+)?)\s*هزار)?"
        )

        def replace_million(match: re.Match[str]) -> str:
            millions = Decimal(match.group(1)) * Decimal("1000000")
            thousands = Decimal(match.group(2) or "0") * Decimal("1000")
            return format(millions + thousands, "f")

        normalized = million_pattern.sub(
            replace_million,
            normalized,
        )

        thousand_pattern = re.compile(r"(\d+(?:\.\d+)?)\s*هزار")

        normalized = thousand_pattern.sub(
            lambda match: format(
                Decimal(match.group(1)) * Decimal("1000"),
                "f",
            ),
            normalized,
        )

        return normalized.lower()

    @staticmethod
    def _extract_numbers(message: str) -> list[Decimal]:
        """Extract numeric values while ignoring gold purity expressions."""

        cleaned_message = re.sub(
            r"\d+\s*عیار",
            "",
            message,
        )

        matches = re.findall(
            r"(?<![a-zA-Z])\d+(?:\.\d+)?",
            cleaned_message,
        )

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

    @staticmethod
    def _data_unavailable(message: str) -> dict[str, object]:
        return {
            "message": message,
            "data": {
                "status": "data_unavailable",
                "calculation_type": "total",
            },
        }