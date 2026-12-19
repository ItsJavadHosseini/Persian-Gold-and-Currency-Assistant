
from decimal import Decimal, InvalidOperation

from bs4 import BeautifulSoup

from persian_gold_and_currency_assistant.ingestion.contracts import PriceQuote


class EstjtPriceExtractor:
    """Extract gold prices from the Estjt reference price table."""

    SOURCE_ID = "estjt"
    INSTRUMENT = "gold_18k"
    UNIT = "IRT"

    DIGIT_TRANSLATION = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789",
    )

    def extract(self, page) -> PriceQuote:
        # Step 1: Validate the source.
        if page.source_id != self.SOURCE_ID:
            raise ValueError(
                f"Expected source '{self.SOURCE_ID}', "
                f"got '{page.source_id}'"
            )

        # Step 2: Parse the HTML document.
        soup = BeautifulSoup(page.body, "html.parser")

        # Step 3: Locate the gold table and its column indexes.
        price_table = None
        current_price_index = None
        instrument_index = None

        for table in soup.find_all("table"):
            for row in table.find_all("tr"):
                cells = row.find_all(["th", "td"])
                headers = [
                    self._normalize_text(cell.get_text(" ", strip=True))
                    for cell in cells
                ]

                if "نوع طلا" in headers and "نرخ فعلی" in headers:
                    price_table = table
                    instrument_index = headers.index("نوع طلا")
                    current_price_index = headers.index("نرخ فعلی")
                    break

            if price_table is not None:
                break

        if price_table is None:
            raise ValueError("Estjt gold price table was not found")

        # Step 4: Find the 18-karat gold row.
        raw_value = None

        for row in price_table.find_all("tr"):
            cells = row.find_all(["th", "td"])

            if not cells:
                continue

            if max(instrument_index, current_price_index) >= len(cells):
                continue

            instrument_name = self._normalize_text(
                cells[instrument_index].get_text(" ", strip=True)
            )

            if instrument_name == "طلای ۱۸ عیار":
                raw_value = cells[current_price_index].get_text(
                    " ",
                    strip=True,
                )
                break

        if not raw_value:
            raise ValueError("18-karat gold price was not found")

        # Step 5: Normalize and validate the extracted price.
        value = self._normalize_number(raw_value)

        if value <= 0:
            raise ValueError("Extracted price must be positive")

        # Step 6: Build the standardized quote.
        return PriceQuote(
            source_id=self.SOURCE_ID,
            instrument=self.INSTRUMENT,
            value=value,
            unit=self.UNIT,
            source_url=page.requested_url,
            retrieved_at=page.retrieved_at,
            raw_value=raw_value,
            metadata={
    "http_status": page.status_code,
    "content_type": page.content_type,
    "unit_status": "verified",
    "unit_confirmation": "user_confirmed",},)

    @staticmethod
    def _normalize_text(value: str) -> str:
        return " ".join(value.replace("\u200c", " ").split())

    @classmethod
    def _normalize_number(cls, raw_value: str) -> Decimal:
        normalized = raw_value.translate(cls.DIGIT_TRANSLATION)

        # Estjt uses Persian separators between digit groups.
        for separator in (",", "٬", "٫", " ", "\u00a0"):
            normalized = normalized.replace(separator, "")

        try:
            return Decimal(normalized)
        except InvalidOperation as error:
            raise ValueError(
                f"Invalid price value: {raw_value!r}"
            ) from error
