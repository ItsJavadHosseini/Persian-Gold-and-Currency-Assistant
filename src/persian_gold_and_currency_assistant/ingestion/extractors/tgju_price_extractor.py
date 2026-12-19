from datetime import datetime, time, timedelta
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup

from persian_gold_and_currency_assistant.ingestion.contracts import (
    FetchedPage,
    PriceQuote,
)


class TGJUPriceExtractor:
    """Extract current gold and currency prices from TGJU HTML pages."""

    INSTRUMENTS = {
        "/profile/geram18": "gold_18k",
        "/profile/price_dollar_rl": "usd",
    }

    TEHRAN_TZ = ZoneInfo("Asia/Tehran")

    DIGIT_TRANSLATION = str.maketrans(
        "۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩",
        "01234567890123456789",
    )

    def extract(self, page: FetchedPage) -> PriceQuote:
        """Extract a single price quote from an approved TGJU page."""

        if page.source_id != "tgju":
            raise ValueError(
                f"Expected source_id='tgju', got '{page.source_id}'."
            )

        instrument = self._get_instrument(page.requested_url)

        soup = BeautifulSoup(page.body, "html.parser")

        current_price = self._extract_current_price(soup)
        unit = self._extract_unit(soup)
        last_rate_time = self._extract_last_rate_time(soup)

        source_updated_at = self._parse_source_updated_at(
            last_rate_time,
            page.retrieved_at,
        )

        return PriceQuote(
            source_id="tgju",
            instrument=instrument,
            value=current_price,
            unit=unit,
            source_url=page.requested_url,
            retrieved_at=page.retrieved_at,
            source_updated_at=source_updated_at,
            raw_value=self._extract_raw_current_price(soup),
            metadata={
                "source_updated_time": last_rate_time,
                "http_status": page.status_code,
                "content_type": page.content_type,
            },
        )

    def _get_instrument(self, url: str) -> str:
        """Resolve the financial instrument from the page URL."""

        from urllib.parse import urlparse

        path = urlparse(url).path.rstrip("/")

        instrument = self.INSTRUMENTS.get(path)

        if instrument is None:
            raise ValueError(f"Unsupported TGJU price URL: {url}")

        return instrument

    def _extract_current_price(self, soup: BeautifulSoup) -> Decimal:
        """Extract and parse the current price."""

        raw_value = self._extract_raw_current_price(soup)
        normalized = self._normalize_number(raw_value)

        try:
            value = Decimal(normalized)
        except InvalidOperation as exc:
            raise ValueError(
                f"Invalid TGJU price value: {raw_value!r}"
            ) from exc

        if not value.is_finite() or value <= 0:
            raise ValueError(
                f"TGJU price must be finite and positive: {raw_value!r}"
            )

        return value

    def _extract_raw_current_price(self, soup: BeautifulSoup) -> str:
        """Find the value associated with the current-price row."""

        for row in soup.find_all("tr"):
            cells = row.find_all(["th", "td"], recursive=False)

            if len(cells) != 2:
                continue

            label = cells[0].get_text(" ", strip=True)

            if label == "نرخ فعلی":
                return cells[1].get_text(" ", strip=True)

        raise ValueError("Current price row was not found in TGJU HTML.")

    def _extract_unit(self, soup: BeautifulSoup) -> str:
        """Detect the currency unit from the page metadata."""

        unit_container = soup.select_one(".top-header-item-block-3")

        if unit_container is None:
            raise ValueError("TGJU currency unit information was not found.")

        unit_text = unit_container.get_text(" ", strip=True)

        if "ریال" in unit_text:
            return "IRR"

        if "تومان" in unit_text:
            return "IRT"

        raise ValueError(f"Unsupported TGJU currency unit: {unit_text!r}")

    def _extract_last_rate_time(self, soup: BeautifulSoup) -> str | None:
        """Extract the displayed last-rate time."""

        for row in soup.find_all("tr"):
            cells = row.find_all(["th", "td"], recursive=False)

            if len(cells) != 2:
                continue

            label = cells[0].get_text(" ", strip=True)

            if label == "زمان ثبت آخرین نرخ":
                return cells[1].get_text(" ", strip=True)

        return None

    def _parse_source_updated_at(
        self,
        raw_time: str | None,
        retrieved_at: datetime,
    ) -> datetime | None:
        """Convert the displayed Tehran time into a timezone-aware datetime."""

        if raw_time is None:
            return None

        if (
            retrieved_at.tzinfo is None
            or retrieved_at.utcoffset() is None
        ):
            raise ValueError("retrieved_at must be timezone-aware.")

        normalized = raw_time.translate(self.DIGIT_TRANSLATION).strip()

        try:
            parsed_time = datetime.strptime(
                normalized,
                "%H:%M:%S",
            ).time()
        except ValueError:
            return None

        local_retrieved_at = retrieved_at.astimezone(self.TEHRAN_TZ)

        source_updated_at = datetime.combine(
            local_retrieved_at.date(),
            parsed_time,
            tzinfo=self.TEHRAN_TZ,
        )

        # Handle a source update that belongs to the previous Tehran day.
        if source_updated_at - local_retrieved_at > timedelta(hours=12):
            source_updated_at -= timedelta(days=1)

        return source_updated_at

    @classmethod
    def _normalize_number(cls, value: str) -> str:
        """Normalize Persian digits and remove thousands separators."""

        normalized = value.translate(cls.DIGIT_TRANSLATION)

        normalized = (
            normalized
            .replace(",", "")
            .replace("٬", "")
            .replace(" ", "")
            .replace("\u00a0", "")
        )

        return normalized