import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from app.models.dealer import Dealer
from app.models.opportunity import Opportunity
from app.models.sale import Sale
from app.schemas.dealers import DealerCreate, DealerReassign
from app.schemas.opportunities import OpportunityCloseWon
from app.schemas.sales import SaleStatusChange
from app.services.dealer_service import DealerService
from app.services.opportunities_crud_service import OpportunityCRUDService
from app.services.sale_service import SaleService


class FakeTransaction:
    def __init__(self, session: "FakeSession") -> None:
        self.session = session

    async def __aenter__(self) -> None:
        self.session.begin_count += 1

    async def __aexit__(self, *args: object) -> None:
        return None


class FakeSession:
    def __init__(self) -> None:
        self.begin_count = 0

    def begin(self) -> FakeTransaction:
        return FakeTransaction(self)

    async def flush(self) -> None:
        return None

    async def refresh(self, _: object) -> None:
        return None


class FakeSaleRepository:
    def __init__(self, source: Sale, replacement: Sale) -> None:
        self.source = source
        self.replacement = replacement
        self.reassigned: tuple[uuid.UUID, uuid.UUID] | None = None

    async def get(self, sale_id: uuid.UUID, *, for_update: bool = False):
        return self.source if sale_id == self.source.id else self.replacement

    async def get_for_assignment(self, sale_id: uuid.UUID):
        return self.replacement if sale_id == self.replacement.id else None

    async def count_dealers(self, _: uuid.UUID) -> int:
        return 2

    async def reassign_all_dealers(
        self, *, source_sale_id: uuid.UUID, target_sale_id: uuid.UUID
    ) -> int:
        self.reassigned = (source_sale_id, target_sale_id)
        return 2


@pytest.mark.asyncio
async def test_terminate_sale_reassigns_all_dealers_in_one_transaction() -> None:
    source = Sale(id=uuid.uuid4(), name="Source", email="source@example.com", status="active")
    replacement = Sale(id=uuid.uuid4(), name="Target", email="target@example.com", status="active")
    session = FakeSession()
    repository = FakeSaleRepository(source, replacement)
    service = SaleService(session)  # type: ignore[arg-type]
    service.repository = repository  # type: ignore[assignment]

    result = await service.change_status(
        source.id,
        SaleStatusChange(status="terminated", replacement_sale_id=replacement.id),
    )

    assert session.begin_count == 1
    assert repository.reassigned == (source.id, replacement.id)
    assert result.status == "terminated"


class FakeDealerRepository:
    def __init__(self, dealer: Dealer | None = None) -> None:
        self.dealer = dealer

    async def get(self, _: uuid.UUID, *, for_update: bool = False):
        return self.dealer

    async def add(self, dealer: Dealer) -> Dealer:
        dealer.id = uuid.uuid4()
        self.dealer = dealer
        return dealer


class ActiveSaleRepository:
    def __init__(self, sale: Sale) -> None:
        self.sale = sale

    async def get_for_assignment(self, _: uuid.UUID) -> Sale:
        return self.sale


class CapturingContactRepository:
    def __init__(self) -> None:
        self.contact = None

    async def add(self, contact):
        self.contact = contact
        return contact


@pytest.mark.asyncio
async def test_reassign_dealer_runs_in_one_transaction() -> None:
    target_sale = Sale(id=uuid.uuid4(), name="Target", email="target2@example.com", status="active")
    dealer = Dealer(
        id=uuid.uuid4(),
        sale_id=uuid.uuid4(),
        code="D-REASSIGN",
        name="Dealer",
        status="active",
    )
    session = FakeSession()
    service = DealerService(session)  # type: ignore[arg-type]
    service.repository = FakeDealerRepository(dealer)  # type: ignore[assignment]
    service.sale_repository = ActiveSaleRepository(target_sale)  # type: ignore[assignment]

    result = await service.reassign(dealer.id, DealerReassign(sale_id=target_sale.id))

    assert session.begin_count == 1
    assert result.sale_id == target_sale.id


@pytest.mark.asyncio
async def test_create_active_dealer_and_primary_contact_runs_in_one_transaction() -> None:
    sale = Sale(id=uuid.uuid4(), name="Sale", email="sale3@example.com", status="active")
    session = FakeSession()
    dealer_repository = FakeDealerRepository()
    contact_repository = CapturingContactRepository()
    service = DealerService(session)  # type: ignore[arg-type]
    service.repository = dealer_repository  # type: ignore[assignment]
    service.contact_repository = contact_repository  # type: ignore[assignment]
    service.sale_repository = ActiveSaleRepository(sale)  # type: ignore[assignment]
    payload = DealerCreate.model_validate(
        {
            "sale_id": sale.id,
            "code": "D-CREATE",
            "name": "Created Dealer",
            "primary_contact": {
                "name": "Owner",
                "role": "owner",
                "email": "owner@example.com",
            },
        }
    )

    dealer = await service.create(payload)

    assert session.begin_count == 1
    assert contact_repository.contact.dealer_id == dealer.id
    assert contact_repository.contact.is_primary is True
    assert contact_repository.contact.status == "active"


class FakeOpportunityRepository:
    def __init__(self, opportunity: Opportunity) -> None:
        self.opportunity = opportunity

    async def get(self, _: uuid.UUID, *, for_update: bool = False) -> Opportunity:
        return self.opportunity


@pytest.mark.asyncio
async def test_close_won_runs_in_one_transaction() -> None:
    opportunity = Opportunity(
        id=uuid.uuid4(),
        dealer_id=uuid.uuid4(),
        title="Negotiated Opportunity",
        expected_value=Decimal("1000.00"),
        status="negotiation",
        expected_close_date=date.today() + timedelta(days=5),
    )
    session = FakeSession()
    service = OpportunityCRUDService(session)  # type: ignore[arg-type]
    service.repository = FakeOpportunityRepository(opportunity)  # type: ignore[assignment]
    closed_at = datetime.now(UTC)

    result = await service.close_won(
        opportunity.id,
        OpportunityCloseWon(actual_value=Decimal("950.00"), closed_at=closed_at),
    )

    assert session.begin_count == 1
    assert result.status == "won"
    assert result.actual_value == Decimal("950.00")
    assert result.closed_at == closed_at
