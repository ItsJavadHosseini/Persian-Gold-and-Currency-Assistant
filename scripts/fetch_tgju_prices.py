
from pathlib import Path

from persian_gold_and_currency_assistant.ingestion.extractors.tgju_price_extractor import (
    TGJUPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
)
from persian_gold_and_currency_assistant.ingestion.sources.tgju import (
    TGJUSource,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


URLS = {
    "طلای ۱۸ عیار": "https://www.tgju.org/profile/geram18",
    "دلار آزاد": "https://www.tgju.org/profile/price_dollar_rl",
}


def main() -> None:
    # Step 1: Configure the approved source URLs.
    approved_urls = list(URLS.values())

    # Step 2: Initialize the source, extractor, and storage.
    source = TGJUSource(approved_urls=approved_urls)
    extractor = TGJUPriceExtractor()

    store = PriceJSONLStore(
        Path("data/prices/tgju_prices.jsonl")
    )

    # Step 3: Initialize the price service.
    service = PriceService(
        source=source,
        extractor=extractor,
        store=store,
    )

    print("\n========== TGJU PRICE UPDATE ==========\n")

    successful_quotes = 0

    # Step 4: Fetch and store each instrument.
    for name, url in URLS.items():
        try:
            quote = service.get_quote(url)

            print(f"Instrument: {name}")
            print(f"Price: {quote.value:,.0f}")
            print(f"Unit: {quote.unit}")
            print(
                f"Market update time: "
                f"{quote.metadata.get('source_updated_time', 'Unknown')}"
            )
            print(f"Retrieved at: {quote.retrieved_at.isoformat()}")
            print("-" * 40)

            successful_quotes += 1

        except Exception as error:
            print(f"Failed to retrieve {name}: {error}")
            print("-" * 40)

    print(
        f"\nSuccessfully retrieved and stored: "
        f"{successful_quotes}/{len(URLS)}"
    )
    print(f"Storage: {store.file_path}")


if __name__ == "__main__":
    main()
