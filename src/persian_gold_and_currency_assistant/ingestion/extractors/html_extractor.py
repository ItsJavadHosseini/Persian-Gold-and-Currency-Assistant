import hashlib
from datetime import timezone
from html import unescape
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from persian_gold_and_currency_assistant.ingestion.contracts import (
    CrawledDocument,
    FetchedPage,
)


class HTMLExtractor:
    """Extract normalized text and metadata from HTML pages."""

    def extract(self, page: FetchedPage) -> CrawledDocument:
        content_type = page.content_type.lower()

        if "html" not in content_type:
            raise ValueError(
                f"Unsupported content type: {page.content_type}"
            )

        encoding = self._detect_encoding(content_type)
        html = page.body.decode(encoding, errors="replace")

        soup = BeautifulSoup(html, "html.parser")

        for element in soup(
            ["script", "style", "noscript", "svg", "iframe"]
        ):
            element.decompose()

        title = self._extract_title(soup)
        content = self._extract_content(soup)

        canonical_url = self._extract_canonical_url(
            soup,
            page.requested_url,
        )

        content_hash = hashlib.sha256(
            content.encode("utf-8")
        ).hexdigest()

        metadata = {
            "http_status": page.status_code,
            "original_content_type": page.content_type,
            "encoding": encoding,
        }

        return CrawledDocument(
            source_id=page.source_id,
            source_url=page.requested_url,
            canonical_url=canonical_url,
            title=title,
            content=content,
            content_type="text/html",
            retrieved_at=page.retrieved_at.astimezone(timezone.utc),
            content_hash=content_hash,
            metadata=metadata,
        )

    @staticmethod
    def _detect_encoding(content_type: str) -> str:
        for part in content_type.split(";")[1:]:
            key, separator, value = part.strip().partition("=")

            if separator and key.lower() == "charset":
                return value.strip("\"' ")

        return "utf-8"

    @staticmethod
    def _extract_title(soup: BeautifulSoup) -> str:
        if soup.title and soup.title.string:
            return soup.title.string.strip()

        heading = soup.find("h1")

        if heading:
            return heading.get_text(" ", strip=True)

        return ""

    @staticmethod
    def _extract_content(soup: BeautifulSoup) -> str:
        main_content = soup.find("main") or soup.find("article") or soup.body

        if main_content is None:
            main_content = soup

        text = main_content.get_text(separator="\n", strip=True)

        lines = [
            unescape(line).strip()
            for line in text.splitlines()
            if line.strip()
        ]

        return "\n".join(lines)

    @staticmethod
    def _extract_canonical_url(
        soup: BeautifulSoup,
        requested_url: str,
    ) -> str:
        canonical_tag = soup.find(
            "link",
            rel=lambda value: value and "canonical" in value,
        )

        if canonical_tag and canonical_tag.get("href"):
            return urljoin(
                requested_url,
                canonical_tag["href"].strip(),
            )

        return requested_url