from decimal import Decimal

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.opportunity import Opportunity
from app.services.opportunity_service import OPEN_OPPORTUNITY_STATUSES


class DashboardRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def aggregate(self) -> tuple[int, Decimal, Decimal, dict[str, int]]:
        open_statuses = tuple(OPEN_OPPORTUNITY_STATUSES)
        row = (
            await self._session.execute(
                select(
                    func.count().filter(Opportunity.status.in_(open_statuses)),
                    func.coalesce(
                        func.sum(
                            case(
                                (Opportunity.status.in_(open_statuses), Opportunity.expected_value),
                                else_=0,
                            )
                        ),
                        0,
                    ),
                    func.coalesce(
                        func.sum(
                            case((Opportunity.status == "won", Opportunity.actual_value), else_=0)
                        ),
                        0,
                    ),
                )
            )
        ).one()
        status_rows = await self._session.execute(
            select(Opportunity.status, func.count()).group_by(Opportunity.status)
        )
        return (
            int(row[0]),
            Decimal(row[1]),
            Decimal(row[2]),
            {status: int(count) for status, count in status_rows},
        )
