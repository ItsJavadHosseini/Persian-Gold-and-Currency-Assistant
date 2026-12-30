"""Gmail draft creation API routes."""

import logging

from fastapi import APIRouter, HTTPException, status

from persian_gold_and_currency_assistant.api.schemas.gmail import (
    GmailDraftRequest,
    GmailDraftResponse,
)
from persian_gold_and_currency_assistant.gmail.drafts import (
    GmailDraftError,
    GmailDraftService,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/gmail",
    tags=["Gmail Drafts"],
)

draft_service = GmailDraftService()


@router.post(
    "/drafts",
    response_model=GmailDraftResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_gmail_draft(
    request: GmailDraftRequest,
) -> GmailDraftResponse:
    """Create a Gmail draft without sending it."""
    if not request.confirmed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Explicit user confirmation is required.",
        )

    try:
        result = draft_service.create_draft(
            to=request.to,
            subject=request.subject,
            body=request.body,
            cc=request.cc,
            bcc=request.bcc,
        )

        return GmailDraftResponse(**result)

    except GmailDraftError as exc:
        logger.warning(
            "Gmail draft creation failed: %s",
            exc,
        )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception(
            "Unexpected Gmail draft creation error."
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not create Gmail draft.",
        ) from exc
