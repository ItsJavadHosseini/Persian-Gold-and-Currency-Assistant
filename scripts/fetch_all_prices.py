from pathlib import Path
from time import perf_counter

from persian_gold_and_currency_assistant.ingestion.extractors.estjt_price_extractor import (
    EstjtPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.extractors.tgju_price_extractor import (
    TGJUPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
)
from persian_gold_and_currency_assistant.ingestion.quality_report import (
    QualityReportBuilder,
)
from persian_gold_and_currency_assistant.ingestion.sources.estjt import (
    EstjtSource,
)
from persian_gold_and_currency_assistant.ingestion.sources.tgju import (
    TGJUSource,
)
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


TGJU_URLS = {
    "gold_18k": "https://www.tgju.org/profile/geram18",
    "usd": "https://www.tgju.org/profile/price_dollar_rl",
}

ESTJT_URL = "https://www.estjt.ir/price/"

QUALITY_REPORT_PATH = Path(
    "data/reports/price_quality_report.json"
)


def fetch_tgju_prices(
    report_builder: QualityReportBuilder,
) -> tuple[int, int]:
    """Fetch TGJU prices and add their results to the quality report."""

    source = TGJUSource(
        approved_urls=list(TGJU_URLS.values()),
    )
    extractor = TGJUPriceExtractor()

    store = PriceJSONLStore(
        Path("data/prices/tgju_prices.jsonl")
    )

    service = PriceService(
        source=source,
        extractor=extractor,
        store=store,
    )

    successful = 0
    failed = 0

    print("\n========== TGJU ==========\n")

    for instrument, url in TGJU_URLS.items():
        start_time = perf_counter()

        try:
            result = service.get_quote_with_validation(url)
            duration = perf_counter() - start_time

            quote = result.quote

            report_builder.add_success(
                result=result,
                duration_seconds=duration,
            )

            print(f"Instrument: {quote.instrument}")

            # Display original source price.
            print(f"Original price: {quote.value:,.0f} {quote.unit}")

            # Display normalized price.
            normalized = result.normalized_price
            print(f"Normalized price: {normalized.value:,.0f} {normalized.unit}")

            print(f"Conversion factor: {normalized.conversion_factor}")

            print(
                "Market update time: "
                f"{quote.metadata.get('source_updated_time', 'Unknown')}"
            )
            print(f"Retrieved at: {quote.retrieved_at.isoformat()}")
            print(f"Duration: {duration:.3f}s")

            if result.validation.warnings:
                print("Warnings:")
                for warning in result.validation.warnings:
                    print(f"  - {warning}")

            print("-" * 40)

            successful += 1

        except Exception as error:
            duration = perf_counter() - start_time

            report_builder.add_failure(
                source_id="tgju",
                instrument=instrument,
                error=error,
                duration_seconds=duration,
            )

            print(f"Failed to retrieve {instrument}: {error}")
            print(f"Duration: {duration:.3f}s")
            print("-" * 40)

            failed += 1

    print(f"TGJU result: {successful} successful, {failed} failed")

    return successful, failed


def fetch_estjt_prices(
    report_builder: QualityReportBuilder,
) -> tuple[int, int]:
    """Fetch Estjt prices and add the result to the quality report."""

    source = EstjtSource(
        approved_urls=[ESTJT_URL],
    )
    extractor = EstjtPriceExtractor()

    store = PriceJSONLStore(
        Path("data/prices/estjt_prices.jsonl")
    )

    service = PriceService(
        source=source,
        extractor=extractor,
        store=store,
    )

    successful = 0
    failed = 0

    print("\n========== ESTJT ==========\n")

    start_time = perf_counter()

    try:
        result = service.get_quote_with_validation(ESTJT_URL)
        duration = perf_counter() - start_time

        quote = result.quote

        report_builder.add_success(
            result=result,
            duration_seconds=duration,
        )

        print(f"Instrument: {quote.instrument}")

        # Display original source price.
        print(f"Original price: {quote.value:,.0f} {quote.unit}")

        # Display normalized price.
        normalized = result.normalized_price
        print(f"Normalized price: {normalized.value:,.0f} {normalized.unit}")

        print(f"Conversion factor: {normalized.conversion_factor}")

        print(f"Unit status: {quote.metadata['unit_status']}")
        print(f"Retrieved at: {quote.retrieved_at.isoformat()}")
        print(f"Duration: {duration:.3f}s")

        if result.validation.warnings:
            print("Warnings:")
            for warning in result.validation.warnings:
                print(f"  - {warning}")

        print("-" * 40)

        successful += 1

    except Exception as error:
        duration = perf_counter() - start_time

        report_builder.add_failure(
            source_id="estjt",
            instrument="gold_18k",
            error=error,
            duration_seconds=duration,
        )

        print(f"Failed to retrieve Estjt gold price: {error}")
        print(f"Duration: {duration:.3f}s")
        print("-" * 40)

        failed += 1

    print(f"Estjt result: {successful} successful, {failed} failed")

    return successful, failed


def main() -> None:
    print("\n========================================")
    print("       MARKET PRICE INGESTION")
    print("========================================")

    report_builder = QualityReportBuilder()

    total_successful = 0
    total_failed = 0

    # Fetch TGJU prices independently.
    successful, failed = fetch_tgju_prices(report_builder)
    total_successful += successful
    total_failed += failed

    # Fetch Estjt prices independently.
    successful, failed = fetch_estjt_prices(report_builder)
    total_successful += successful
    total_failed += failed

    # Build and persist the final quality report.
    report = report_builder.build()
    report.write_json(QUALITY_REPORT_PATH)

    print("\n========================================")
    print("             FINAL SUMMARY")
    print("========================================")
    print(f"Successful: {total_successful}")
    print(f"Failed: {total_failed}")
    print(f"Total: {total_successful + total_failed}")
    print(f"Warnings: {report.warning_count}")
    print(f"Validation errors: {report.error_count}")
    print(f"Duration: {report.duration_seconds:.3f}s")
    print(f"Quality report: {QUALITY_REPORT_PATH}")
    print("========================================\n")

    if total_failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
