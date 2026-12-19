from dataclasses import dataclass

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote
from persian_gold_and_currency_assistant.ingestion.sources.base import BaseSource
from persian_gold_and_currency_assistant.ingestion.storage.price_jsonl_store import (
    PriceJSONLStore,
)
from persian_gold_and_currency_assistant.ingestion.validators.price_validator import (
    PriceQuoteValidator,
    ValidationResult,
)
from persian_gold_and_currency_assistant.ingestion.normalization.unit_normalizer import (
    NormalizedPrice,
    UnitNormalizer,
)



@dataclass(frozen=True, slots=True)
class PriceServiceResult:
    """Price quote together with validation and normalization results."""

    quote: PriceQuote
    validation: ValidationResult
    normalized_price: NormalizedPrice


class PriceValidationError(ValueError):
    """Raised when a price quote fails validation."""

    def __init__(self, result: ValidationResult) -> None:
        self.result = result
        message = "; ".join(result.errors)
        super().__init__(f"Price quote validation failed: {message}")


class PriceService:
    """Coordinate price retrieval, extraction, validation, and storage."""

    def __init__(
    self,
    source: BaseSource,
    extractor,
    store: PriceJSONLStore | None = None,
    validator: PriceQuoteValidator | None = None,
    normalizer: UnitNormalizer | None = None,
) -> None:
        self.source = source
        self.extractor = extractor
        self.store = store
        self.validator = validator or PriceQuoteValidator()
        self.normalizer = normalizer or UnitNormalizer()
    def get_quote(self, url: str) -> PriceQuote:
        """Return a validated quote while preserving the original API."""

        result = self.get_quote_with_validation(url)
        return result.quote

    def get_quote_with_validation(
        self,
        url: str,
    ) -> PriceServiceResult:
        """Fetch, extract, validate, and optionally store a price quote."""

        # Step 1: Fetch the source page.
        page = self.source.fetch(url)

        # Step 2: Validate the HTTP response.
        if not 200 <= page.status_code < 300:
            raise RuntimeError(
                f"Price source returned HTTP {page.status_code}: {url}"
            )

        # Step 3: Extract the standardized price quote.
        quote = self.extractor.extract(page)

        # Step 4: Validate the extracted quote.
        validation = self.validator.validate(quote)

        if not validation.is_valid:
            raise PriceValidationError(validation)

        normalized_price = self.normalizer.normalize(quote)

        # Step 5: Persist only valid quotes.
        if self.store is not None:
            self.store.write(quote)

        return PriceServiceResult(
    quote=quote,
    validation=validation,
    normalized_price=normalized_price,
)