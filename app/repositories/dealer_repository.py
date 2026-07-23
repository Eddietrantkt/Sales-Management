import uuid

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.dealer import Dealer
from app.models.dealer_contact import DealerContact


class DealerRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, dealer: Dealer) -> Dealer:
        self._session.add(dealer)
        await self._session.flush()
        return dealer

    async def get(
        self, dealer_id: uuid.UUID, *, for_update: bool = False, with_contacts: bool = False
    ) -> Dealer | None:
        statement = select(Dealer).where(Dealer.id == dealer_id)
        if with_contacts:
            statement = statement.options(selectinload(Dealer.contacts))
        if for_update:
            statement = statement.with_for_update()
        return (await self._session.execute(statement)).scalar_one_or_none()

    async def list(
        self,
        *,
        sale_id: uuid.UUID | None,
        status: str | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Dealer], int]:
        filters = []
        if sale_id:
            filters.append(Dealer.sale_id == sale_id)
        if status:
            filters.append(Dealer.status == status)
        rows = await self._session.scalars(
            select(Dealer)
            .where(*filters)
            .order_by(Dealer.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        total = await self._session.scalar(select(func.count()).select_from(Dealer).where(*filters))
        return list(rows), int(total or 0)

    async def count_active_primary_contacts(self, dealer_id: uuid.UUID) -> int:
        value = await self._session.scalar(
            select(func.count())
            .select_from(DealerContact)
            .where(
                DealerContact.dealer_id == dealer_id,
                DealerContact.status == "active",
                DealerContact.is_primary.is_(True),
            )
        )
        return int(value or 0)


class DealerContactRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, contact: DealerContact) -> DealerContact:
        self._session.add(contact)
        await self._session.flush()
        return contact

    async def get(
        self, dealer_id: uuid.UUID, contact_id: uuid.UUID, *, for_update: bool = False
    ) -> DealerContact | None:
        statement = select(DealerContact).where(
            DealerContact.id == contact_id, DealerContact.dealer_id == dealer_id
        )
        if for_update:
            statement = statement.with_for_update()
        return (await self._session.execute(statement)).scalar_one_or_none()

    async def list_by_dealer(self, dealer_id: uuid.UUID) -> list[DealerContact]:
        rows = await self._session.scalars(
            select(DealerContact)
            .where(DealerContact.dealer_id == dealer_id)
            .order_by(DealerContact.is_primary.desc(), DealerContact.created_at.desc())
        )
        return list(rows)

    async def clear_active_primary(self, dealer_id: uuid.UUID) -> None:
        await self._session.execute(
            update(DealerContact)
            .where(
                DealerContact.dealer_id == dealer_id,
                DealerContact.status == "active",
                DealerContact.is_primary.is_(True),
            )
            .values(is_primary=False)
        )
