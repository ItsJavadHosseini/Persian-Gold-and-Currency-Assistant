
from pathlib import Path

from persian_gold_and_currency_assistant.ingestion.extractors.estjt_price_extractor import (
    EstjtPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
)
from persian_gold_and_currency_assistant.ingestion.sources.estjt import (
    EstjtSource,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


PRICE_URL = "https://www.estjt.ir/price/"


def main() -> None:
    # Step 1: Configure the approved source URL.
    source = EstjtSource(
        approved_urls=[PRICE_URL],
    )

    # Step 2: Initialize the extractor and storage.
    extractor = EstjtPriceExtractor()

    store = PriceJSONLStore(
        Path("data/prices/estjt_prices.jsonl")
    )

    # Step 3: Initialize the shared price service.
    service = PriceService(
        source=source,
        extractor=extractor,
        store=store,
    )

    print("\n========== ESTJT PRICE UPDATE ==========\n")

    try:
        # Step 4: Fetch, extract, and store the price.
        quote = service.get_quote(PRICE_URL)

        print("Source:", quote.source_id)
        print("Instrument:", quote.instrument)
        print("Price:", f"{quote.value:,.0f}")
        print("Unit:", quote.unit)
        print("Unit status:", quote.metadata["unit_status"])
        print("HTTP status:", quote.metadata["http_status"])
        print("Retrieved at:", quote.retrieved_at.isoformat())

        print("\nPrice successfully retrieved and stored.")

    except Exception as error:
        print("Failed to retrieve Estjt price:", error)

    print("Storage:", store.file_path)


if __name__ == "__main__":
    main()
