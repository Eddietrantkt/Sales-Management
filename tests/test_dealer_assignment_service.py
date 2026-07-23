import uuid

import pytest

from app.models.sale import Sale
from app.services.dealer_assignment_service import (
    DealerAssignmentService,
    SaleNotActiveError,
    SaleNotFoundError,
)


class FakeSaleRepository:
    def __init__(self, sale: Sale | None) -> None:
        self.sale = sale
        self.requested_id: uuid.UUID | None = None

    async def get_for_assignment(self, sale_id: uuid.UUID) -> Sale | None:
        self.requested_id = sale_id
        return self.sale


@pytest.mark.asyncio
async def test_dealer_assignment_accepts_active_sale() -> None:
    sale_id = uuid.uuid4()
    sale = Sale(id=sale_id, name="Active Sale", email="active@example.com", status="active")
    repository = FakeSaleRepository(sale)

    result = await DealerAssignmentService(repository).require_active_sale(sale_id)

    assert result is sale
    assert repository.requested_id == sale_id


@pytest.mark.asyncio
@pytest.mark.parametrize("sale_status", ["inactive", "terminated"])
async def test_dealer_assignment_rejects_non_active_sale(sale_status: str) -> None:
    sale_id = uuid.uuid4()
    sale = Sale(
        id=sale_id,
        name="Unavailable Sale",
        email="unavailable@example.com",
        status=sale_status,
    )

    with pytest.raises(SaleNotActiveError, match="is not active"):
        await DealerAssignmentService(FakeSaleRepository(sale)).require_active_sale(sale_id)


@pytest.mark.asyncio
async def test_dealer_assignment_rejects_unknown_sale() -> None:
    sale_id = uuid.uuid4()

    with pytest.raises(SaleNotFoundError, match="was not found"):
        await DealerAssignmentService(FakeSaleRepository(None)).require_active_sale(sale_id)
