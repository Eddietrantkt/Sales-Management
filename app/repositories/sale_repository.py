import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.sale import Sale


class SaleRepository:
    """Read Sale assignment state inside the caller's transaction."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, sale: Sale) -> Sale:
        self._session.add(sale)
        await self._session.flush()
        return sale

    async def get(self, sale_id: uuid.UUID, *, for_update: bool = False) -> Sale | None:
        statement = select(Sale).where(Sale.id == sale_id)
        if for_update:
            statement = statement.with_for_update()
        return (await self._session.execute(statement)).scalar_one_or_none()

    async def list(self, *, status: str | None, limit: int, offset: int) -> tuple[list[Sale], int]:
        filters = [Sale.status == status] if status else []
        rows = await self._session.scalars(
            select(Sale)
            .where(*filters)
            .order_by(Sale.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        total = await self._session.scalar(select(func.count()).select_from(Sale).where(*filters))
        return list(rows), int(total or 0)

    async def reassign_all_dealers(
        self, *, source_sale_id: uuid.UUID, target_sale_id: uuid.UUID
    ) -> int:
        from app.models.dealer import Dealer

        result = await self._session.execute(
            update(Dealer).where(Dealer.sale_id == source_sale_id).values(sale_id=target_sale_id)
        )
        return int(result.rowcount or 0)  # type: ignore[attr-defined]

    async def count_dealers(self, sale_id: uuid.UUID) -> int:
        from app.models.dealer import Dealer

        value = await self._session.scalar(
            select(func.count()).select_from(Dealer).where(Dealer.sale_id == sale_id)
        )
        return int(value or 0)

    async def get_for_assignment(self, sale_id: uuid.UUID) -> Sale | None:
        return await self.get(sale_id, for_update=True)
