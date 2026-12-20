from fastapi import APIRouter

from persian_gold_and_currency_assistant.api.schemas.market_data import (
    HealthResponse,
)


router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
)
def health_check() -> HealthResponse:
    """Check whether the API application is running."""

    return HealthResponse(
        status="ok",
        version="0.1.0",
    )