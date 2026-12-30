"""Prepare email drafts using a language model."""

import json
import re

from persian_gold_and_currency_assistant.generation.base import (
    LLMProvider,
)


class EmailDraftHandler:
    """Generate email content without accessing Gmail."""

    SYSTEM_PROMPT = """
You are an email drafting assistant.

Prepare an email based on the user's request.

Return ONLY a valid JSON object with exactly these fields:
{
    "to": null,
    "subject": "Email subject",
    "body": "Complete email body"
}

Rules:
- Write the email in the language requested by the user.
- If no recipient email address is explicitly provided,
  set "to" to null.
- Never invent an email address.
- Never invent facts, dates, promises, or commitments.
- Use placeholders when essential information is missing.
- Keep the subject concise and relevant.
- The body must contain the complete email text.
- Do not include Markdown code fences.
"""

    def __init__(
        self,
        llm_provider: LLMProvider,
    ) -> None:
        self.llm_provider = llm_provider

    async def handle(self, message: str) -> dict:
        """Generate an email draft for user review."""

        prompt = (
            "Prepare an email draft based on this request.\n\n"
            f"User request:\n{message}"
        )

        response = await self.llm_provider.generate(
            prompt,
            system_prompt=self.SYSTEM_PROMPT,
        )

        try:
            cleaned = re.sub(
                r"^```(?:json)?\s*|\s*```$",
                "",
                response.strip(),
                flags=re.IGNORECASE,
            )

            result = json.loads(cleaned)

        except json.JSONDecodeError as exc:
            raise ValueError(
                "The language model returned invalid email JSON."
            ) from exc

        if (
            not isinstance(result, dict)
            or set(result) != {"to", "subject", "body"}
        ):
            raise ValueError(
                "The generated email has an invalid structure."
            )

        recipient = result["to"]
        subject = result["subject"]
        body = result["body"]

        if recipient is not None and not isinstance(recipient, str):
            raise ValueError("Invalid email recipient.")

        if (
            not isinstance(subject, str)
            or not subject.strip()
            or not isinstance(body, str)
            or not body.strip()
        ):
            raise ValueError("Generated email content is incomplete.")

        if recipient is not None:
            recipient = recipient.strip() or None

        subject = subject.strip()
        body = body.strip()

        return {
            "message": "پیش‌نویس ایمیل آماده شد. لطفاً اطلاعات آن را بررسی کنید.",
            "data": {
                "status": "pending_confirmation",
                "to": recipient,
                "subject": subject,
                "body": body,
            },
        }
