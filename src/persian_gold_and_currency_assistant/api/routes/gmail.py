"""Gmail OAuth API routes."""

import logging

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse

from persian_gold_and_currency_assistant.gmail.oauth import (
    GmailOAuthError,
    GmailOAuthService,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/gmail/oauth",
    tags=["Gmail OAuth"],
)

# One OAuth service instance per application process.
oauth_service = GmailOAuthService()


@router.get("/start")
async def start_gmail_authorization() -> RedirectResponse:
    """Redirect the user to Google's OAuth consent screen."""

    try:
        authorization_url = oauth_service.start_authorization()

    except Exception as exc:
        logger.exception("Could not start Gmail OAuth flow.")

        raise HTTPException(
            status_code=500,
            detail="Could not start Gmail authorization.",
        ) from exc

    return RedirectResponse(
        url=authorization_url,
        status_code=302,
    )


@router.get("/callback")
async def gmail_oauth_callback(
    request: Request,
) -> JSONResponse:
    """Handle Google's OAuth callback."""

    state = request.query_params.get("state")

    if not state:
        raise HTTPException(
            status_code=400,
            detail="Missing OAuth state.",
        )

    if request.query_params.get("error"):
        raise HTTPException(
            status_code=400,
            detail="Google authorization was denied or cancelled.",
        )

    try:
        credentials = oauth_service.complete_authorization(
            authorization_response=str(request.url),
            state=state,
        )

    except GmailOAuthError as exc:
        logger.warning("Gmail OAuth callback failed: %s", exc)

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Unexpected Gmail OAuth callback error.")

        raise HTTPException(
            status_code=500,
            detail="Gmail authorization could not be completed.",
        ) from exc

    return JSONResponse(
        content={
            "status": "connected",
            "message": "Gmail authorization completed successfully.",
            "token_saved": True,
            "has_refresh_token": bool(
                credentials.refresh_token
            ),
        }
    )