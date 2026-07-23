import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessRuleError, NotFoundError
from app.models.dealer import Dealer
from app.models.dealer_contact import DealerContact
from app.repositories.dealer_repository import DealerContactRepository, DealerRepository
from app.repositories.sale_repository import SaleRepository
from app.schemas.common import Page
from app.schemas.dealers import (
    DealerCreate,
    DealerReassign,
    DealerResponse,
    DealerStatusChange,
    DealerUpdate,
)
from app.services.dealer_assignment_service import (
    DealerAssignmentService,
    SaleNotActiveError,
    SaleNotFoundError,
)
from app.services.utils import raise_integrity_conflict


class DealerService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = DealerRepository(session)
        self.contact_repository = DealerContactRepository(session)
        self.sale_repository = SaleRepository(session)

    async def _require_active_sale(self, sale_id: uuid.UUID) -> None:
        try:
            await DealerAssignmentService(self.sale_repository).require_active_sale(sale_id)
        except SaleNotFoundError as exc:
            raise NotFoundError("Sale", sale_id) from exc
        except SaleNotActiveError as exc:
            raise BusinessRuleError(str(exc)) from exc

    async def create(self, payload: DealerCreate) -> Dealer:
        try:
            async with self.session.begin():
                await self._require_active_sale(payload.sale_id)
                dealer_data = payload.model_dump(exclude={"primary_contact"})
                dealer = await self.repository.add(Dealer(**dealer_data))
                if payload.primary_contact is not None:
                    contact_data = payload.primary_contact.model_dump()
                    contact_data.update(is_primary=True, status="active")
                    await self.contact_repository.add(
                        DealerContact(dealer_id=dealer.id, **contact_data)
                    )
                await self.session.flush()
                await self.session.refresh(dealer)
            return dealer
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def list(
        self,
        *,
        sale_id: uuid.UUID | None,
        status: str | None,
        limit: int,
        offset: int,
    ) -> Page[DealerResponse]:
        rows, total = await self.repository.list(
            sale_id=sale_id, status=status, limit=limit, offset=offset
        )
        return Page(items=rows, total=total, limit=limit, offset=offset)

    async def get(self, dealer_id: uuid.UUID, *, with_contacts: bool = False) -> Dealer:
        dealer = await self.repository.get(dealer_id, with_contacts=with_contacts)
        if dealer is None:
            raise NotFoundError("Dealer", dealer_id)
        return dealer

    async def update(self, dealer_id: uuid.UUID, payload: DealerUpdate) -> Dealer:
        try:
            async with self.session.begin():
                dealer = await self.repository.get(dealer_id, for_update=True)
                if dealer is None:
                    raise NotFoundError("Dealer", dealer_id)
                for field, value in payload.model_dump(exclude_unset=True).items():
                    setattr(dealer, field, value)
                await self.session.flush()
                await self.session.refresh(dealer)
            return dealer
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def reassign(self, dealer_id: uuid.UUID, payload: DealerReassign) -> Dealer:
        try:
            async with self.session.begin():
                await self._require_active_sale(payload.sale_id)
                dealer = await self.repository.get(dealer_id, for_update=True)
                if dealer is None:
                    raise NotFoundError("Dealer", dealer_id)
                dealer.sale_id = payload.sale_id
                await self.session.flush()
                await self.session.refresh(dealer)
            return dealer
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def change_status(self, dealer_id: uuid.UUID, payload: DealerStatusChange) -> Dealer:
        try:
            async with self.session.begin():
                dealer = await self.repository.get(dealer_id, for_update=True)
                if dealer is None:
                    raise NotFoundError("Dealer", dealer_id)
                if payload.status == "active":
                    primary_count = await self.repository.count_active_primary_contacts(dealer_id)
                    if primary_count != 1:
                        raise BusinessRuleError(
                            "Active Dealer requires exactly one active primary contact",
                            details={"active_primary_contacts": primary_count},
                        )
                dealer.status = payload.status
                await self.session.flush()
                await self.session.refresh(dealer)
            return dealer
        except IntegrityError as exc:
            raise_integrity_conflict(exc)
