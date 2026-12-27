from typing import Protocol


class LLMProvider(Protocol):
    """Contract for language model providers."""

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
    ) -> str:
        """Generate a text response."""
        ...