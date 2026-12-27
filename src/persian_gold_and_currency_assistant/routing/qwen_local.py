import json

import httpx

from persian_gold_and_currency_assistant.routing.base import Router
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
    RoutingInput,
)
from persian_gold_and_currency_assistant.routing.errors import (
    RouterConnectionError,
    RouterResponseError,
    RouterServiceError,
)


class QwenLocalRouter(Router):
    """Route user requests using a local Qwen model served by Ollama."""

    def __init__(
        self,
        model: str = "qwen3-4b-local",
        base_url: str = "http://127.0.0.1:11434",
        timeout: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.transport = transport

    async def classify(
        self,
        routing_input: RoutingInput,
    ) -> RoutingDecision:
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": self._system_prompt(),
                },
                {
                    "role": "user",
                    "content": self._build_prompt(routing_input),
                },
            ],
            "format": {
                "type": "object",
                "properties": {
                    "route": {
                        "type": "string",
                        "enum": [route.value for route in Route],
                    }
                },
                "required": ["route"],
                "additionalProperties": False,
            },
            "stream": False,
            "think": False,
            "options": {
                "temperature": 0,
                "num_predict": 24,
            },
        }

        try:
            async with httpx.AsyncClient(
                timeout=self.timeout,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    f"{self.base_url}/api/chat",
                    json=payload,
                )
                response.raise_for_status()

        except httpx.HTTPStatusError as exc:
            raise RouterServiceError(
                status_code=exc.response.status_code
            ) from exc

        except httpx.RequestError as exc:
            raise RouterConnectionError(
                "Could not communicate with the Ollama server."
            ) from exc

        return self._parse_response(response)

    @staticmethod
    def _parse_response(response: httpx.Response) -> RoutingDecision:
        """Validate Ollama output and build a routing decision."""

        try:
            result = response.json()
        except ValueError as exc:
            raise RouterResponseError(
                "Ollama returned invalid JSON."
            ) from exc

        if not isinstance(result, dict):
            raise RouterResponseError(
                "Ollama response must be a JSON object."
            )

        message = result.get("message")

        if not isinstance(message, dict):
            raise RouterResponseError(
                "Ollama response does not contain a valid message object."
            )

        content = message.get("content")

        if not isinstance(content, str) or not content.strip():
            raise RouterResponseError(
                "Ollama response does not contain valid message content."
            )

        try:
            decision_data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise RouterResponseError(
                "Ollama message content is not valid JSON."
            ) from exc

        if (
            not isinstance(decision_data, dict)
            or set(decision_data) != {"route"}
        ):
            raise RouterResponseError(
                "Ollama must return an object containing only the route field."
            )

        route_value = decision_data["route"]

        if not isinstance(route_value, str):
            raise RouterResponseError(
                "Routing decision must contain a string route."
            )

        try:
            route = Route(route_value)
        except ValueError as exc:
            raise RouterResponseError(
                "Ollama returned an unknown routing destination."
            ) from exc

        return RoutingDecision(
            route=route,
            provider="qwen",
        )

    @staticmethod
    def _system_prompt() -> str:
        return """
You are an intent classifier for a Persian gold and currency assistant.

Choose exactly one route:

- quote: Requests for current or historical gold and currency prices.
  A question asking for the price of 18-karat gold is quote, not rag.
- rag: Questions asking for financial explanations, concepts, rules, or knowledge.
- calculation: Mathematical calculations involving gold and currency.
- divar_search: Requests to search listings on Divar.
- clarification: Requests that cannot be classified without more information.
- out_of_scope: Requests unrelated to supported capabilities.

Use conversation history to understand the latest user message.
Classify the latest request only.
Return only the JSON object required by the schema.
"""

    @staticmethod
    def _build_prompt(routing_input: RoutingInput) -> str:
        history = [
            {
                "role": message.role,
                "content": message.content,
            }
            for message in routing_input.conversation_history
        ]

        return json.dumps(
            {
                "conversation_history": history,
                "latest_user_message": routing_input.message,
            },
            ensure_ascii=False,
        )