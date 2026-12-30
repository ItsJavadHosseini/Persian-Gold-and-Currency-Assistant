"""Request and response schemas for Gmail API."""

from pydantic import BaseModel, Field, field_validator


class GmailDraftRequest(BaseModel):
    """Request schema for creating a Gmail draft."""

    to: str = Field(min_length=3, max_length=320)
    subject: str = Field(min_length=1, max_length=998)
    body: str = Field(min_length=1)
    cc: str | None = None
    bcc: str | None = None
    confirmed: bool

    @field_validator("to", "cc", "bcc")
    @classmethod
    def validate_email_address(
        cls,
        value: str | None,
    ) -> str | None:
        """Perform basic email address validation."""

        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("Email address cannot be empty.")

        if value.count("@") != 1:
            raise ValueError("Invalid email address.")

        local_part, domain = value.rsplit("@", 1)

        if (
            not local_part
            or not domain
            or "." not in domain
            or domain.startswith(".")
            or domain.endswith(".")
        ):
            raise ValueError("Invalid email address.")

        return value


class GmailDraftResponse(BaseModel):
    """Response schema for a created Gmail draft."""

    status: str
    draft_id: str
    thread_id: str