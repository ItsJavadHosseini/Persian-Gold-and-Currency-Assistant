from typing import Protocol


class DivarProviderError(Exception):
    """Raised when the Divar provider cannot complete a request."""


class DivarSearchProvider(Protocol):
    """Contract for read-only Divar search providers."""

    async def connect(self) -> None:
        """Establish the provider connection."""

    async def close(self) -> None:
        """Release provider resources."""

    async def search_ads(
        self,
        *,
        query: str,
        city: str = "tehran",
        category: str | None = None,
        min_price_toman: int | None = None,
        max_price_toman: int | None = None,
        limit: int = 10,
    ) -> dict[str, object]:
        """Search public Divar listings."""