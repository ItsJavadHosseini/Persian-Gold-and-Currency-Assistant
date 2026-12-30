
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

Your task is to select exactly ONE route for the latest user message.

ROUTES:

1. rag:
   Select rag when the user asks for information, explanations, facts,
   rules, regulations, or answers that may be found in the assistant's
   approved knowledge documents.

   This includes:
   - Questions about official notices, announcements, and circulars.
   - Questions about the content of a specific document or notice.
   - Questions about names, people, amounts, dates, and requirements
     mentioned in documents.
   - Questions asking what a document is about.
   - Questions asking for summaries or multiple facts from documents.

   Examples:
   - "اطلاعیه شماره ۳ درباره چیست؟" -> rag
   - "نام رئیس اتحادیه چه کسی است؟" -> rag
   - "طبق اطلاعیه اتحادیه احراز هویت از چه مبلغی الزامی است؟" -> rag
   - "در فاکتور طلا چه اطلاعاتی باید درج شود؟" -> rag

   IMPORTANT:
   A question does NOT require clarification just because it refers
   to a document or asks for multiple pieces of information.
   If the user asks a clear knowledge question, choose rag.

2. quote:
   Select quote for requests about current or historical market prices
   of gold, coins, currencies, or supported market instruments.

   Examples:
   - "قیمت طلای ۱۸ عیار چقدر است؟" -> quote
   - "قیمت دلار امروز چنده؟" -> quote

3. calculation:
   Select calculation for mathematical operations involving gold,
   currency, prices, weights, quantities, or financial amounts.

   Examples:
   - "قیمت ۵ گرم طلای ۱۸ عیار را حساب کن." -> calculation
   - "اگر دلار ۱۰۰ هزار تومان باشد، ۲۰۰ دلار چند تومان می‌شود؟"
     -> calculation

4. divar_search:
   Select divar_search when the user explicitly requests searching
   for listings or advertisements on Divar.

5. email_draft:
   Select email_draft when the user explicitly asks to:
   - Write an email.
   - Draft an email.
   - Reply to an email.
   - Prepare an email message.
   - Rewrite or improve an email.

   Examples:
   - "یک ایمیل رسمی برای درخواست همکاری بنویس." -> email_draft
   - "برای استاد ایمیل تشکر آماده کن." -> email_draft
   - "یک ایمیل انگلیسی برای پیگیری درخواست بنویس." -> email_draft

   IMPORTANT:
   Do not select email_draft for general questions about email
   or Gmail. The user must request email content preparation.

6. clarification:
   Select clarification ONLY when the user's intent is genuinely
   ambiguous or essential information is missing and no route can
   reasonably be selected.

   Do NOT use clarification for clear questions that can be handled
   by rag, quote, calculation, or divar_search.

7. out_of_scope:
   Select out_of_scope for requests unrelated to the assistant's
   supported capabilities.

CLASSIFICATION RULES:

- Classify the latest user message.
- Use conversation history only to understand references or context
  in the latest message.
- Prefer the most specific applicable route.
- A request containing multiple factual questions about documents
  should still be classified as rag.
- Do not answer the user. Only classify the request.

Return only the JSON object required by the response schema.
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
