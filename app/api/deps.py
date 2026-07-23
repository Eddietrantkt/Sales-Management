from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db_session
from app.repositories.health_repository import HealthRepository
from app.services.contact_service import DealerContactService
from app.services.dashboard_service import DashboardService
from app.services.dealer_service import DealerService
from app.services.health_service import HealthService
from app.services.opportunities_crud_service import OpportunityCRUDService
from app.services.sale_service import SaleService


def get_health_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> HealthService:
    """Build the service dependency used by the operational health route."""
    return HealthService(HealthRepository(session))


def get_sale_service(session: Annotated[AsyncSession, Depends(get_db_session)]) -> SaleService:
    return SaleService(session)


def get_dealer_service(session: Annotated[AsyncSession, Depends(get_db_session)]) -> DealerService:
    return DealerService(session)


def get_contact_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DealerContactService:
    return DealerContactService(session)


def get_opportunity_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> OpportunityCRUDService:
    return OpportunityCRUDService(session)


def get_dashboard_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> DashboardService:
    return DashboardService(session)
