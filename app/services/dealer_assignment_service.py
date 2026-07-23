import uuid
from typing import Protocol

from app.models.sale import Sale


class SaleAssignmentRepository(Protocol):
    async def get_for_assignment(self, sale_id: uuid.UUID) -> Sale | None: ...


class SaleNotFoundError(LookupError):
    """Raised when the requested Sale does not exist."""


class SaleNotActiveError(ValueError):
    """Raised when a Dealer is assigned to a non-active Sale."""


class DealerAssignmentService:
    """Validate the Sale side of Dealer create/transfer transactions."""

    def __init__(self, repository: SaleAssignmentRepository) -> None:
        self._repository = repository

    async def require_active_sale(self, sale_id: uuid.UUID) -> Sale:
        sale = await self._repository.get_for_assignment(sale_id)
        if sale is None:
            raise SaleNotFoundError(f"Sale {sale_id} was not found")
        if sale.status != "active":
            raise SaleNotActiveError(f"Sale {sale_id} is not active")
        return sale
