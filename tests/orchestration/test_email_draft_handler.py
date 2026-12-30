
import json
from unittest.mock import AsyncMock

import pytest

from persian_gold_and_currency_assistant.orchestration.handlers.email_draft import (
    EmailDraftHandler,
)
from persian_gold_and_currency_assistant.orchestration.orchestrator import (
    Orchestrator,
)
from persian_gold_and_currency_assistant.routing.contracts import (
    Route,
    RoutingDecision,
)


class FakeLLMProvider:
    def __init__(self, response: str) -> None:
        self.response = response
        self.generate = AsyncMock(return_value=response)


class FakeRouter:
    def __init__(self, route: Route) -> None:
        self.classify = AsyncMock(
            return_value=RoutingDecision(
                route=route,
                provider="test",
                confidence=1.0,
            )
        )


@pytest.mark.asyncio
async def test_email_draft_handler_generates_email():
    provider = FakeLLMProvider(
        json.dumps(
            {
                "to": "test@example.com",
                "subject": "درخواست همکاری",
                "body": "با سلام، مایل به همکاری با مجموعه شما هستم.",
            },
            ensure_ascii=False,
        )
    )

    handler = EmailDraftHandler(
        llm_provider=provider,
    )

    result = await handler.handle(
        "یک ایمیل رسمی برای درخواست همکاری بنویس."
    )

    assert result["data"]["status"] == "pending_confirmation"
    assert result["data"]["to"] == "test@example.com"
    assert result["data"]["subject"] == "درخواست همکاری"
    assert result["message"] == (
    "پیش‌نویس ایمیل آماده شد. لطفاً اطلاعات آن را بررسی کنید."
)

    provider.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_email_draft_handler_does_not_invent_recipient():
    provider = FakeLLMProvider(
        json.dumps(
            {
                "to": None,
                "subject": "درخواست همکاری",
                "body": "با سلام، مایل به همکاری هستم.",
            },
            ensure_ascii=False,
        )
    )

    handler = EmailDraftHandler(
        llm_provider=provider,
    )

    result = await handler.handle(
        "یک ایمیل رسمی برای درخواست همکاری بنویس."
    )

    assert result["data"]["to"] is None
    assert result["data"]["status"] == "pending_confirmation"


@pytest.mark.asyncio
async def test_email_draft_handler_rejects_invalid_json():
    provider = FakeLLMProvider(
        "This is not valid JSON."
    )

    handler = EmailDraftHandler(
        llm_provider=provider,
    )

    with pytest.raises(ValueError):
        await handler.handle("یک ایمیل بنویس.")


@pytest.mark.asyncio
async def test_email_draft_handler_rejects_invalid_structure():
    provider = FakeLLMProvider(
        json.dumps(
            {
                "to": None,
                "subject": "Test",
                "body": "Test body",
                "extra": "unexpected field",
            }
        )
    )

    handler = EmailDraftHandler(
        llm_provider=provider,
    )

    with pytest.raises(ValueError):
        await handler.handle("یک ایمیل بنویس.")


@pytest.mark.asyncio
async def test_orchestrator_dispatches_email_draft_route():
    router = FakeRouter(Route.EMAIL_DRAFT)

    email_draft_handler = AsyncMock()
    email_draft_handler.handle.return_value = {
        "message": "پیش‌نویس ایمیل آماده شد.",
        "data": {
            "status": "pending_confirmation",
            "to": None,
            "subject": "درخواست همکاری",
            "body": "با سلام",
        },
    }

    orchestrator = Orchestrator(
        router=router,
        quote_handler=AsyncMock(),
        calculation_handler=AsyncMock(),
        email_draft_handler=email_draft_handler,
    )

    response = await orchestrator.handle(
        "یک ایمیل رسمی برای درخواست همکاری بنویس."
    )

    assert response.routing_decision.route == Route.EMAIL_DRAFT
    assert response.data["status"] == "pending_confirmation"
    assert response.data["subject"] == "درخواست همکاری"

    email_draft_handler.handle.assert_awaited_once_with(
        "یک ایمیل رسمی برای درخواست همکاری بنویس."
    )
