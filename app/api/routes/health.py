import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import get_health_service
from app.schemas.health import HealthResponse
from app.services.health_service import DatabaseUnavailableError, HealthService

logger = logging.getLogger(__name__)

router = APIRouter(tags=["operational"])


@router.get("/health", response_model=HealthResponse, summary="Check API and database health")
async def health_check(
    service: Annotated[HealthService, Depends(get_health_service)],
) -> HealthResponse:
    """Return success only when the application can execute a database ping."""
    try:
        await service.check_database()
    except DatabaseUnavailableError as exc:
        logger.warning(
            "health_check_database_unavailable error_type=%s",
            type(exc.__cause__).__name__,
        )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc

    return HealthResponse()
