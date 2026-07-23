import uuid
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dealer import Dealer
from app.models.opportunity import Opportunity


class OpportunityRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, opportunity: Opportunity) -> Opportunity:
        self._session.add(opportunity)
        await self._session.flush()
        return opportunity

    async def get(
        self, opportunity_id: uuid.UUID, *, for_update: bool = False
    ) -> Opportunity | None:
        statement = select(Opportunity).where(Opportunity.id == opportunity_id)
        if for_update:
            statement = statement.with_for_update()
        return (await self._session.execute(statement)).scalar_one_or_none()

    async def list(
        self,
        *,
        dealer_id: uuid.UUID | None,
        sale_id: uuid.UUID | None,
        status: str | None,
        expected_close_from: date | None,
        expected_close_to: date | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Opportunity], int]:
        filters = []
        if dealer_id:
            filters.append(Opportunity.dealer_id == dealer_id)
        if status:
            filters.append(Opportunity.status == status)
        if expected_close_from:
            filters.append(Opportunity.expected_close_date >= expected_close_from)
        if expected_close_to:
            filters.append(Opportunity.expected_close_date <= expected_close_to)
        statement = select(Opportunity)
        count_statement = select(func.count()).select_from(Opportunity)
        if sale_id:
            statement = statement.join(Dealer, Opportunity.dealer_id == Dealer.id)
            count_statement = count_statement.join(Dealer, Opportunity.dealer_id == Dealer.id)
            filters.append(Dealer.sale_id == sale_id)
        rows = await self._session.scalars(
            statement.where(*filters)
            .order_by(Opportunity.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        total = await self._session.scalar(count_statement.where(*filters))
        return list(rows), int(total or 0)
