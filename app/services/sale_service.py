import uuid

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessRuleError, NotFoundError
from app.models.sale import Sale
from app.repositories.sale_repository import SaleRepository
from app.schemas.common import Page
from app.schemas.sales import SaleCreate, SaleResponse, SaleStatusChange, SaleUpdate
from app.services.dealer_assignment_service import (
    DealerAssignmentService,
    SaleNotActiveError,
    SaleNotFoundError,
)
from app.services.utils import raise_integrity_conflict


class SaleService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = SaleRepository(session)

    async def create(self, payload: SaleCreate) -> Sale:
        try:
            async with self.session.begin():
                sale = await self.repository.add(Sale(**payload.model_dump()))
            return sale
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def list(self, *, status: str | None, limit: int, offset: int) -> Page[SaleResponse]:
        rows, total = await self.repository.list(status=status, limit=limit, offset=offset)
        return Page(items=rows, total=total, limit=limit, offset=offset)

    async def get(self, sale_id: uuid.UUID) -> Sale:
        sale = await self.repository.get(sale_id)
        if sale is None:
            raise NotFoundError("Sale", sale_id)
        return sale

    async def update(self, sale_id: uuid.UUID, payload: SaleUpdate) -> Sale:
        try:
            async with self.session.begin():
                sale = await self.repository.get(sale_id, for_update=True)
                if sale is None:
                    raise NotFoundError("Sale", sale_id)
                for field, value in payload.model_dump(exclude_unset=True).items():
                    setattr(sale, field, value)
                await self.session.flush()
                await self.session.refresh(sale)
            return sale
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def change_status(self, sale_id: uuid.UUID, payload: SaleStatusChange) -> Sale:
        try:
            async with self.session.begin():
                sale = await self.repository.get(sale_id, for_update=True)
                if sale is None:
                    raise NotFoundError("Sale", sale_id)
                if sale.status == "terminated" and payload.status != "terminated":
                    raise BusinessRuleError("Terminated Sale is a terminal state")
                if payload.status == "terminated":
                    dealer_count = await self.repository.count_dealers(sale_id)
                    if dealer_count:
                        replacement_id = payload.replacement_sale_id
                        if replacement_id is None:
                            raise BusinessRuleError(
                                "replacement_sale_id is required while Sale still has Dealers",
                                details={"assigned_dealers": dealer_count},
                            )
                        if replacement_id == sale_id:
                            raise BusinessRuleError(
                                "Replacement Sale must differ from terminated Sale"
                            )
                        try:
                            await DealerAssignmentService(self.repository).require_active_sale(
                                replacement_id
                            )
                        except SaleNotFoundError as exc:
                            raise NotFoundError("Sale", replacement_id) from exc
                        except SaleNotActiveError as exc:
                            raise BusinessRuleError(str(exc)) from exc
                        await self.repository.reassign_all_dealers(
                            source_sale_id=sale_id, target_sale_id=replacement_id
                        )
                sale.status = payload.status
                await self.session.flush()
                await self.session.refresh(sale)
            return sale
        except IntegrityError as exc:
            raise_integrity_conflict(exc)
