from sqlalchemy.ext.asyncio import AsyncSession

from app.models.constants import OPPORTUNITY_STATUSES
from app.repositories.dashboard_repository import DashboardRepository
from app.schemas.dashboard import DashboardResponse


class DashboardService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = DashboardRepository(session)

    async def get(self) -> DashboardResponse:
        open_count, pipeline, won_value, statuses = await self.repository.aggregate()
        return DashboardResponse(
            open_opportunities=open_count,
            open_pipeline_value=pipeline,
            actual_won_value=won_value,
            opportunities_by_status={
                status: statuses.get(status, 0) for status in OPPORTUNITY_STATUSES
            },
        )
