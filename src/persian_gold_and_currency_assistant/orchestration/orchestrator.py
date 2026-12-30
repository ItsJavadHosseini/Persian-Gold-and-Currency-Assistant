from persian_gold_and_currency_assistant.orchestration.contracts import (
    AssistantResponse,
    HandlerResult,
)
from persian_gold_and_currency_assistant.orchestration.handlers.calculation import (
    CalculationHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.divar_search import (
    DivarSearchHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.email_draft import (
    EmailDraftHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.quote import (
    QuoteHandler,
)
from persian_gold_and_currency_assistant.orchestration.handlers.rag import (
    RAGHandler,
)
from persian_gold_and_currency_assistant.routing.base import Router
from persian_gold_and_currency_assistant.routing.contracts import (
    ConversationMessage,
    Route,
    RoutingInput,
)


class Orchestrator:
    """Coordinate routing and execution of assistant handlers."""

    def __init__(
        self,
        router: Router,
        quote_handler: QuoteHandler,
        calculation_handler: CalculationHandler,
        rag_handler: RAGHandler | None = None,
        divar_search_handler: DivarSearchHandler | None = None,
        email_draft_handler: EmailDraftHandler | None = None,
    ) -> None:
        self.router = router
        self.quote_handler = quote_handler
        self.calculation_handler = calculation_handler
        self.rag_handler = rag_handler
        self.divar_search_handler = divar_search_handler
        self.email_draft_handler = email_draft_handler

    async def handle(
        self,
        message: str,
        conversation_history: tuple[ConversationMessage, ...] = (),
    ) -> AssistantResponse:
        """Route a user message and execute the corresponding handler."""

        routing_input = RoutingInput(
            message=message,
            conversation_history=conversation_history,
        )

        decision = await self.router.classify(routing_input)

        result = await self._dispatch(
            route=decision.route,
            message=message,
        )

        return AssistantResponse(
            message=result.message,
            routing_decision=decision,
            data=result.data,
        )

    async def _dispatch(
        self,
        route: Route,
        message: str,
    ) -> HandlerResult:
        """Dispatch a routing decision to its handler."""

        if route == Route.QUOTE:
            handler_result = await self.quote_handler.handle(message)

            return HandlerResult(
                message=handler_result["message"],
                data=handler_result.get("data", {}),
            )

        if route == Route.CALCULATION:
            handler_result = await self.calculation_handler.handle(message)

            return HandlerResult(
                message=handler_result["message"],
                data=handler_result.get("data", {}),
            )

        if route == Route.RAG:
            if self.rag_handler is None:
                return HandlerResult(
                    message="بخش پاسخ‌گویی مبتنی بر دانش هنوز پیکربندی نشده است.",
                    data={
                        "status": "not_configured",
                        "route": route.value,
                    },
                )

            handler_result = await self.rag_handler.handle(message)

            return HandlerResult(
                message=handler_result["message"],
                data=handler_result.get("data", {}),
            )

        if route == Route.DIVAR_SEARCH:
            if self.divar_search_handler is None:
                return HandlerResult(
                    message="قابلیت جست‌وجوی دیوار هنوز پیکربندی نشده است.",
                    data={
                        "status": "not_configured",
                        "route": route.value,
                    },
                )

            handler_result = await self.divar_search_handler.handle(message)

            return HandlerResult(
                message=handler_result["message"],
                data=handler_result.get("data", {}),
            )

        if route == Route.EMAIL_DRAFT:
            if self.email_draft_handler is None:
                return HandlerResult(
                    message="قابلیت آماده‌سازی ایمیل هنوز پیکربندی نشده است.",
                    data={
                        "status": "not_configured",
                        "route": route.value,
                    },
                )

            handler_result = await self.email_draft_handler.handle(message)

            return HandlerResult(
                message=handler_result["message"],
                data=handler_result.get("data", {}),
            )

        if route == Route.CLARIFICATION:
            return HandlerResult(
                message=(
                    "برای راهنمایی دقیق‌تر، لطفاً درخواست خود را "
                    "با جزئیات بیشتری بیان کنید."
                ),
                data={"status": "clarification_required"},
            )

        if route == Route.OUT_OF_SCOPE:
            return HandlerResult(
                message=(
                    "متأسفم، این درخواست خارج از حوزه قابلیت‌های "
                    "دستیار طلا و ارز است."
                ),
                data={"status": "out_of_scope"},
            )

        raise ValueError(f"Unsupported route: {route}")