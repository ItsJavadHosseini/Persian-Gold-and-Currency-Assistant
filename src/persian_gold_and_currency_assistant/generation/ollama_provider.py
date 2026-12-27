import re
from typing import Any

import httpx


class OllamaProvider:
    """Generate responses using a local Ollama model."""

    def __init__(
        self,
        model: str = "qwen3-4b-local:latest",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 120.0,
        temperature: float = 0.2,
    ) -> None:
        if not model.strip():
            raise ValueError("Model name cannot be empty.")

        if timeout <= 0:
            raise ValueError("Timeout must be positive.")

        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.temperature = temperature

    async def generate(
        self,
        prompt: str,
        *,
        system_prompt: str | None = None,
    ) -> str:
        """Generate a response through Ollama's chat API."""

        if not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Prompt cannot be empty.")

        messages: list[dict[str, str]] = []

        if system_prompt:
            messages.append(
                {
                    "role": "system",
                    "content": system_prompt,
                }
            )

        messages.append(
            {
                "role": "user",
                "content": prompt,
            }
        )

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "think": False,
            "options": {
                "temperature": self.temperature,
            },
        }

        async with httpx.AsyncClient(
            timeout=self.timeout
        ) as client:
            response = await client.post(
                f"{self.base_url}/api/chat",
                json=payload,
            )

            response.raise_for_status()

        result = response.json()

        content = (
            result.get("message", {})
            .get("content", "")
        )

        if not isinstance(content, str) or not content.strip():
            raise ValueError(
                "Ollama returned an empty or invalid response."
            )

        return self._clean_response(content)

    @staticmethod
    def _clean_response(content: str) -> str:
        """Remove any leaked thinking blocks from the response."""

        cleaned = re.sub(
            r"<think>.*?</think>",
            "",
            content,
            flags=re.DOTALL,
        )

        return cleaned.strip()