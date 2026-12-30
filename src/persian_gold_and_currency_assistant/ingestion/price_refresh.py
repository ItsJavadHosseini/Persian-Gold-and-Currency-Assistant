from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from persian_gold_and_currency_assistant.ingestion.extractors.estjt_price_extractor import (
    EstjtPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.extractors.tgju_price_extractor import (
    TGJUPriceExtractor,
)
from persian_gold_and_currency_assistant.ingestion.price_service import (
    PriceService,
    PriceServiceResult,
)
from persian_gold_and_currency_assistant.ingestion.sources.estjt import EstjtSource
from persian_gold_and_currency_assistant.ingestion.sources.tgju import TGJUSource
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)


TGJU_GOLD_URL = "https://www.tgju.org/profile/geram18"
TGJU_USD_URL = "https://www.tgju.org/profile/price_dollar_rl"
ESTJT_GOLD_URL = "https://www.estjt.ir/price/"


@dataclass(frozen=True, slots=True)
class PriceRefreshJob:
    """One independently executable price refresh task."""

    name: str
    service: PriceService
    url: str


@dataclass(frozen=True, slots=True)
class PriceRefreshItem:
    """Result of one price refresh task."""

    name: str
    success: bool
    result: PriceServiceResult | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class PriceRefreshReport:
    """Summary of a complete refresh run."""

    items: tuple[PriceRefreshItem, ...]

    @property
    def succeeded(self) -> int:
        return sum(item.success for item in self.items)

    @property
    def failed(self) -> int:
        return sum(not item.success for item in self.items)

    @property
    def is_successful(self) -> bool:
        return self.failed == 0


class PriceRefreshService:
    """Run independent price refresh jobs without losing previous data."""

    def __init__(self, jobs: Sequence[PriceRefreshJob]) -> None:
        if not jobs:
            raise ValueError("At least one price refresh job is required.")

        self.jobs = tuple(jobs)

    def refresh(self) -> PriceRefreshReport:
        """Execute all jobs, continuing when an individual job fails."""

        items: list[PriceRefreshItem] = []

        for job in self.jobs:
            try:
                result = job.service.get_quote_with_validation(job.url)

                items.append(
                    PriceRefreshItem(
                        name=job.name,
                        success=True,
                        result=result,
                    )
                )

            except Exception as error:
                items.append(
                    PriceRefreshItem(
                        name=job.name,
                        success=False,
                        error=f"{type(error).__name__}: {error}",
                    )
                )

        return PriceRefreshReport(items=tuple(items))


def build_price_refresh_service(
    project_root: Path | None = None,
) -> PriceRefreshService:
    """Build refresh jobs using approved sources and existing stores."""

    root = project_root or Path(__file__).resolve().parents[3]
    prices_dir = root / "data" / "prices"

    tgju_source = TGJUSource(
        approved_urls=[
            TGJU_GOLD_URL,
            TGJU_USD_URL,
        ]
    )

    estjt_source = EstjtSource(
        approved_urls=[
            ESTJT_GOLD_URL,
        ]
    )

    tgju_extractor = TGJUPriceExtractor()
    estjt_extractor = EstjtPriceExtractor()

    tgju_store = PriceJSONLStore(
        prices_dir / "tgju_prices.jsonl"
    )

    estjt_store = PriceJSONLStore(
        prices_dir / "estjt_prices.jsonl"
    )

    jobs = [
        PriceRefreshJob(
            name="TGJU - Gold 18K",
            service=PriceService(
                source=tgju_source,
                extractor=tgju_extractor,
                store=tgju_store,
            ),
            url=TGJU_GOLD_URL,
        ),
        PriceRefreshJob(
            name="TGJU - USD",
            service=PriceService(
                source=tgju_source,
                extractor=tgju_extractor,
                store=tgju_store,
            ),
            url=TGJU_USD_URL,
        ),
        PriceRefreshJob(
            name="ESTJT - Gold 18K",
            service=PriceService(
                source=estjt_source,
                extractor=estjt_extractor,
                store=estjt_store,
            ),
            url=ESTJT_GOLD_URL,
        ),
    ]

    return PriceRefreshService(jobs)


def main() -> int:
    """Run a manual price refresh and print its report."""

    print("Starting market price refresh...\n")

    service = build_price_refresh_service()
    report = service.refresh()

    for item in report.items:
        print(f"[{'OK' if item.success else 'FAILED'}] {item.name}")

        if not item.success:
            print(f"  Error: {item.error}")
            continue

        assert item.result is not None

        quote = item.result.quote
        normalized = item.result.normalized_price

        print(f"  Original price: {quote.value} {quote.unit}")
        print(
            f"  Normalized price: "
            f"{normalized.value} {normalized.unit}"
        )
        print(f"  Retrieved at: {quote.retrieved_at.isoformat()}")

        for warning in item.result.validation.warnings:
            print(f"  Warning: {warning}")

        print()

    print(
        f"Refresh finished: {report.succeeded} succeeded, "
        f"{report.failed} failed."
    )

    return 0 if report.is_successful else 1


if __name__ == "__main__":
    raise SystemExit(main())