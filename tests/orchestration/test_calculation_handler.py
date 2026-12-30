import pytest
from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from persian_gold_and_currency_assistant.market_data.models import (
    FreshnessStatus,
)
from persian_gold_and_currency_assistant.orchestration.handlers.calculation import (
    CalculationHandler,
)



from persian_gold_and_currency_assistant.orchestration.handlers.calculation import (
    CalculationHandler,
)


@pytest.fixture
def handler():
    return CalculationHandler()


@pytest.mark.asyncio
async def test_calculates_total_with_persian_number_expressions(handler):
    message = (
        "اگر قیمت هر گرم طلای ۱۸ عیار ۲۴ میلیون و ۵۰۰ هزار تومان باشد، "
        "قیمت ۳ گرم چقدر می‌شود؟"
    )

    result = await handler.handle(message)

    assert result["data"]["status"] == "success"
    assert result["data"]["calculation_type"] == "total"
    assert result["data"]["quantity"] == "3"
    assert result["data"]["unit_price"] == "24500000"
    assert result["data"]["result"] == "73500000"


@pytest.mark.asyncio
async def test_calculates_total_with_numeric_price(handler):
    message = "قیمت ۲ گرم طلا با نرخ هر گرم ۲۵ میلیون تومان چقدر می‌شود؟"

    result = await handler.handle(message)

    assert result["data"]["status"] == "success"
    assert result["data"]["calculation_type"] == "total"
    assert result["data"]["quantity"] == "2"
    assert result["data"]["unit_price"] == "25000000"
    assert result["data"]["result"] == "50000000"


@pytest.mark.asyncio
async def test_ignores_gold_purity_number(handler):
    message = "قیمت ۳ گرم طلای ۱۸ عیار با نرخ هر گرم ۲۴۵۰۰۰۰۰ تومان چقدر می‌شود؟"

    result = await handler.handle(message)

    assert result["data"]["status"] == "success"
    assert result["data"]["quantity"] == "3"
    assert result["data"]["unit_price"] == "24500000"
    assert result["data"]["result"] == "73500000"


@pytest.mark.asyncio
async def test_returns_clarification_for_incomplete_calculation(handler):
    message = "ارزش کل طلا چقدر است؟"

    result = await handler.handle(message)

    assert result["data"]["status"] == "clarification_required"

def create_market_quote(
    price_irr: Decimal = Decimal("250000000"),
    freshness_status: FreshnessStatus = FreshnessStatus.FRESH,
):
    retrieved_at = datetime.now(timezone.utc)

    return SimpleNamespace(
        quote=SimpleNamespace(
            source_id="tgju",
            source_url="https://www.tgju.org/profile/geram18",
            retrieved_at=retrieved_at,
            source_updated_at=retrieved_at,
        ),
        normalized_price=SimpleNamespace(
            value=price_irr,
        ),
        freshness=SimpleNamespace(
            status=freshness_status,
        ),
    )


class FakeCalculationMarketDataService:
    def __init__(self, market_data):
        self.market_data = market_data

    def get_latest(self, instrument):
        assert instrument == "gold_18k"
        return self.market_data


@pytest.mark.asyncio
async def test_calculates_one_kilogram_using_market_price():
    market_data = SimpleNamespace(
        quotes=(create_market_quote(),),
    )

    handler = CalculationHandler(
        market_data_service=FakeCalculationMarketDataService(market_data)
    )

    result = await handler.handle(
        "قیمت 1 کیلو طلا رو محاسبه کن"
    )

    assert result["data"]["status"] == "success"
    assert result["data"]["calculation_type"] == "total"
    assert result["data"]["quantity"] == "1000"
    assert result["data"]["unit_price"] == "25000000"
    assert Decimal(result["data"]["result"]) == Decimal("25000000000")
    assert result["data"]["price_source"] == "tgju"
    assert result["data"]["freshness"] == "fresh"
    assert result["data"]["warning"] is None


@pytest.mark.asyncio
async def test_calculates_grams_using_market_price():
    market_data = SimpleNamespace(
        quotes=(create_market_quote(),),
    )

    handler = CalculationHandler(
        market_data_service=FakeCalculationMarketDataService(market_data)
    )

    result = await handler.handle(
        "قیمت 5 گرم طلا رو محاسبه کن"
    )

    assert result["data"]["status"] == "success"
    assert result["data"]["quantity"] == "5"
    assert result["data"]["unit_price"] == "25000000"
    assert Decimal(result["data"]["result"]) == Decimal("125000000")


@pytest.mark.asyncio
async def test_does_not_calculate_when_market_price_is_unavailable():
    handler = CalculationHandler(
        market_data_service=FakeCalculationMarketDataService(None)
    )

    result = await handler.handle(
        "قیمت 1 کیلو طلا رو محاسبه کن"
    )

    assert result["data"]["status"] == "data_unavailable"
    assert result["data"]["calculation_type"] == "total"
    assert "قیمت" in result["message"]


@pytest.mark.asyncio
async def test_prefers_fresh_quote_over_newer_stale_quote():
    fresh_quote = create_market_quote(
        price_irr=Decimal("240000000"),
        freshness_status=FreshnessStatus.FRESH,
    )
    stale_quote = create_market_quote(
        price_irr=Decimal("260000000"),
        freshness_status=FreshnessStatus.STALE,
    )

    # Make the stale quote appear more recently retrieved.
    stale_quote.quote.retrieved_at = (
        datetime.now(timezone.utc)
    )

    fresh_quote.quote.retrieved_at = (
        datetime(2026, 12, 28, tzinfo=timezone.utc)
    )

    market_data = SimpleNamespace(
        quotes=(stale_quote, fresh_quote),
    )

    handler = CalculationHandler(
        market_data_service=FakeCalculationMarketDataService(market_data)
    )

    result = await handler.handle(
        "قیمت 1 کیلو طلا رو محاسبه کن"
    )

    assert result["data"]["status"] == "success"
    assert result["data"]["unit_price"] == "24000000"
    assert result["data"]["price_source"] == "tgju"
    assert result["data"]["freshness"] == "fresh"
    assert result["data"]["warning"] is None