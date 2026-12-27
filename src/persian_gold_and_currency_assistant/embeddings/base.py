from collections.abc import Sequence
from typing import Protocol, runtime_checkable


@runtime_checkable
class EmbeddingProvider(Protocol):
    """Contract for interchangeable text embedding providers."""

    @property
    def dimension(self) -> int:
        """Return the dimensionality of generated vectors."""
        ...

    def embed(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:
        """Convert multiple texts into embedding vectors."""
        ...

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        """Convert a single query into an embedding vector."""
        ...