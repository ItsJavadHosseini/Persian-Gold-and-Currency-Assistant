from pathlib import Path

from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.market_data.freshness import (
    FreshnessEvaluator,
)
from persian_gold_and_currency_assistant.market_data.repository import (
    MarketDataRepository,
)
from persian_gold_and_currency_assistant.market_data.service import (
    MarketDataService,
)


def print_market_quote(item) -> None:
    """Display original, normalized, and freshness information."""

    quote = item.quote
    normalized = item.normalized_price
    freshness = item.freshness

    print(f"Source: {quote.source_id}")
    print(f"Instrument: {quote.instrument}")

    print(
        f"Original price: "
        f"{quote.value:,.0f} {quote.unit}"
    )

    print(
        f"Normalized price: "
        f"{normalized.value:,.0f} {normalized.unit}"
    )

    print(f"Conversion factor: {normalized.conversion_factor}")

    print(f"Retrieved at: {quote.retrieved_at.isoformat()}")

    print(
        "Source updated at:",
        (
            quote.source_updated_at.isoformat()
            if quote.source_updated_at is not None
            else "Unknown"
        ),
    )

    print(f"Freshness: {freshness.status.value}")

    if freshness.age is not None:
        print(f"Source data age: {freshness.age}")

    if freshness.reason:
        print(f"Freshness reason: {freshness.reason}")

    print("-" * 50)


def main() -> None:
    # Step 1: Configure storage for each source.
    tgju_store = PriceJSONLStore(
        Path("data/prices/tgju_prices.jsonl")
    )

    estjt_store = PriceJSONLStore(
        Path("data/prices/estjt_prices.jsonl")
    )

    # Step 2: Initialize the multi-source repository.
    repository = MarketDataRepository(
        store=[tgju_store, estjt_store]
    )

    # Step 3: Initialize the market data service.
    service = MarketDataService(
        repository=repository,
        freshness_evaluator=FreshnessEvaluator(),
    )

    print("\n========== MARKET DATA ==========\n")

    # Step 4: Display the latest 18-karat gold prices.
    print("========== 18K GOLD ==========\n")

    gold_data = service.get_latest("gold_18k")

    if gold_data is None:
        print("No gold price data found.")
    else:
        for item in gold_data.quotes:
            print_market_quote(item)

    # Step 5: Display the latest USD price.
    print("\n========== USD ==========\n")

    usd_data = service.get_latest("usd")

    if usd_data is None:
        print("No USD price data found.")
    else:
        for item in usd_data.quotes:
            print_market_quote(item)

    # Step 6: Display recent USD price history.
    print("\n========== USD PRICE HISTORY ==========\n")

    usd_history = service.get_history(
        instrument="usd",
        source_id="tgju",
        limit=5,
    )

    if not usd_history:
        print("No USD history found.")
    else:
        for item in usd_history:
            print_market_quote(item)


if __name__ == "__main__":
    main()