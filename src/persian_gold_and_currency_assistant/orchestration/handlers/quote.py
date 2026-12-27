
from decimal import Decimal, ROUND_HALF_UP

from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


class QuoteHandler:
    """Handle user requests for gold and currency prices."""

    INSTRUMENTS = {
        "gold_18k": {
            "label": "طلای ۱۸ عیار",
            "keywords": (
                "طلای ۱۸",
                "طلای 18",
                "طلا",
                "gold",
            ),
        },
        "usd": {
            "label": "دلار آمریکا",
            "keywords": (
                "دلار",
                "usd",
                "dollar",
            ),
        },
    }

    def __init__(self, market_data_service: MarketDataService) -> None:
        self.market_data_service = market_data_service

    async def handle(self, message: str) -> dict[str, object]:
        """Resolve the requested instrument and retrieve its latest quotes."""

        instrument = self._resolve_instrument(message)

        if instrument is None:
            return {
                "message": (
                    "قیمت کدام مورد را می‌خواهید؟ "
                    "طلای ۱۸ عیار یا دلار آمریکا؟"
                ),
                "data": {
                    "status": "clarification_required",
                },
            }

        market_data = self.market_data_service.get_latest(instrument)

        if market_data is None or not market_data.quotes:
            return {
                "message": (
                    f"در حال حاضر داده‌ای برای "
                    f"{self.INSTRUMENTS[instrument]['label']} "
                    "در دسترس نیست."
                ),
                "data": {
                    "status": "data_unavailable",
                    "instrument": instrument,
                },
            }

        label = self.INSTRUMENTS[instrument]["label"]
        lines = [f"قیمت ثبت‌شده {label}:"]

        quote_data = []

        for market_quote in market_data.quotes:
            quote = market_quote.quote
            normalized = market_quote.normalized_price
            freshness = market_quote.freshness

            # Convert normalized IRR to toman.
            toman_value = (
                normalized.value / Decimal("10")
            ).quantize(
                Decimal("1"),
                rounding=ROUND_HALF_UP,
            )

            formatted_price = f"{toman_value:,.0f}"

            freshness_label = {
                FreshnessStatus.FRESH: "به‌روز",
                FreshnessStatus.STALE: "قدیمی",
                FreshnessStatus.UNKNOWN: "نامشخص",
            }[freshness.status]

            lines.append(
                f"\n- منبع: {quote.source_id}"
                f"\n  قیمت: {formatted_price} تومان"
                f"\n  وضعیت داده: {freshness_label}"
                f"\n  زمان دریافت: {quote.retrieved_at.isoformat()}"
                f"\n  منبع اطلاعات: {quote.source_url}"
            )

            quote_data.append(
                {
                    "source_id": quote.source_id,
                    "value_toman": str(toman_value),
                    "unit": "IRT",
                    "retrieved_at": quote.retrieved_at.isoformat(),
                    "freshness": freshness.status.value,
                    "source_url": quote.source_url,
                }
            )

        has_stale_data = any(
            item["freshness"] != FreshnessStatus.FRESH.value
            for item in quote_data
        )

        if has_stale_data:
            lines.append(
                "\nتوجه: حداقل یکی از داده‌های نمایش‌داده‌شده "
                "به‌روز نیست یا وضعیت تازگی آن مشخص نشده است."
            )

        return {
            "message": "\n".join(lines),
            "data": {
                "status": "success",
                "instrument": instrument,
                "quotes": quote_data,
            },
        }

    @classmethod
    def _resolve_instrument(cls, message: str) -> str | None:
        """Map Persian or English instrument names to internal identifiers."""

        normalized_message = message.strip().lower()

        for instrument, config in cls.INSTRUMENTS.items():
            if any(
                keyword.lower() in normalized_message
                for keyword in config["keywords"]
            ):
                return instrument

        return None
