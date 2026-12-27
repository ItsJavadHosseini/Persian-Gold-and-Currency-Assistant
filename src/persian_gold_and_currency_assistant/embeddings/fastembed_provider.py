from collections.abc import Sequence
from pathlib import Path

from fastembed import TextEmbedding


class FastEmbedProvider:
    """Generate text embeddings using FastEmbed."""

    DEFAULT_MODEL = "Qwen/Qwen3-Embedding-0.6B-Q"
    DEFAULT_DIMENSION = 1024

    def __init__(
        self,
        *,
        model_name: str = DEFAULT_MODEL,
        dimension: int = DEFAULT_DIMENSION,
        cache_dir: str | Path | None = None,
        providers: list[str] | None = None,
    ) -> None:
        if dimension <= 0:
            raise ValueError("dimension must be positive.")

        self.model_name = model_name
        self._dimension = dimension

        self.cache_dir = (
            Path(cache_dir)
            if cache_dir is not None
            else Path.home() / ".cache" / "fastembed"
        )

        self.providers = providers or ["CPUExecutionProvider"]
        self._model: TextEmbedding | None = None

    @property
    def dimension(self) -> int:
        """Return the dimensionality of generated vectors."""
        return self._dimension

    def _initialize(self) -> None:
        """Load the embedding model only when first needed."""

        if self._model is not None:
            return

        self._model = TextEmbedding(
            model_name=self.model_name,
            cache_dir=str(self.cache_dir),
            providers=self.providers,
        )

    def embed(
        self,
        texts: Sequence[str],
    ) -> list[list[float]]:
        """Convert multiple texts into embedding vectors."""

        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("All input texts must be non-empty strings.")

        self._initialize()

        assert self._model is not None

        vectors = self._model.embed(
            list(texts),
            batch_size=32,
        )

        results = [
            [float(value) for value in vector]
            for vector in vectors
        ]

        if any(len(vector) != self.dimension for vector in results):
            raise ValueError(
                "Generated embedding dimension does not match "
                f"configured dimension ({self.dimension})."
            )

        if len(results) != len(texts):
            raise RuntimeError(
                "Number of generated vectors does not match input texts."
            )

        return results

    def embed_query(
        self,
        text: str,
    ) -> list[float]:
        """Convert a single query into an embedding vector."""

        return self.embed([text])[0]