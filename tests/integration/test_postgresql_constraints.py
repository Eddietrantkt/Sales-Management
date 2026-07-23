import os
import uuid
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest
from alembic.config import Config
from sqlalchemy import Connection, Engine, create_engine, delete, insert, update
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import get_settings
from app.models import Dealer, DealerContact, Opportunity, Sale

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(
        not TEST_DATABASE_URL,
        reason="Set TEST_DATABASE_URL to a disposable PostgreSQL database",
    ),
]


def _sync_url(url: str) -> str:
    return url.replace("postgresql+asyncpg://", "postgresql+psycopg://", 1).replace(
        "postgresql://", "postgresql+psycopg://", 1
    )


def _async_url(url: str) -> str:
    return url.replace("postgresql+psycopg://", "postgresql+asyncpg://", 1).replace(
        "postgresql://", "postgresql+asyncpg://", 1
    )


@pytest.fixture(scope="session")
def migrated_engine() -> Iterator[Engine]:
    assert TEST_DATABASE_URL is not None
    original_app_database_url = os.environ.get("APP_DATABASE_URL")
    os.environ["APP_DATABASE_URL"] = _async_url(TEST_DATABASE_URL)
    get_settings.cache_clear()
    try:
        command.upgrade(Config("alembic.ini"), "head")
        engine = create_engine(_sync_url(TEST_DATABASE_URL))
        yield engine
        engine.dispose()
    finally:
        if original_app_database_url is None:
            os.environ.pop("APP_DATABASE_URL", None)
        else:
            os.environ["APP_DATABASE_URL"] = original_app_database_url
        get_settings.cache_clear()


@pytest.fixture
def connection(migrated_engine: Engine) -> Iterator[Connection]:
    with migrated_engine.connect() as connection:
        connection.begin()
        try:
            yield connection
        finally:
            if connection.in_transaction():
                connection.rollback()


def _insert_sale(connection: Connection, *, status: str = "active") -> uuid.UUID:
    sale_id = uuid.uuid4()
    connection.execute(
        insert(Sale).values(
            id=sale_id,
            name="Constraint Test Sale",
            email=f"{sale_id}@example.com",
            status=status,
        )
    )
    return sale_id


def _insert_dealer(
    connection: Connection,
    sale_id: uuid.UUID,
    *,
    status: str = "active",
    with_primary_contact: bool = True,
) -> uuid.UUID:
    dealer_id = uuid.uuid4()
    connection.execute(
        insert(Dealer).values(
            id=dealer_id,
            sale_id=sale_id,
            code=f"D-{str(dealer_id).upper()}",
            name="Constraint Test Dealer",
            status=status,
        )
    )
    if with_primary_contact:
        _insert_primary_contact(connection, dealer_id)
    return dealer_id


def _insert_primary_contact(connection: Connection, dealer_id: uuid.UUID) -> uuid.UUID:
    contact_id = uuid.uuid4()
    connection.execute(
        insert(DealerContact).values(
            id=contact_id,
            dealer_id=dealer_id,
            name="Primary Contact",
            role="owner",
            email=f"{contact_id}@example.com",
            is_primary=True,
            status="active",
        )
    )
    return contact_id


def _opportunity_values(dealer_id: uuid.UUID, **overrides: object) -> dict[str, object]:
    values: dict[str, object] = {
        "id": uuid.uuid4(),
        "dealer_id": dealer_id,
        "title": "Constraint Test Opportunity",
        "expected_value": Decimal("1000.00"),
        "actual_value": None,
        "status": "new",
        "expected_close_date": date.today() + timedelta(days=30),
        "closed_at": None,
        "lost_reason": None,
    }
    values.update(overrides)
    return values


def test_dealer_cannot_reference_inactive_sale(connection: Connection) -> None:
    sale_id = _insert_sale(connection, status="inactive")
    _insert_dealer(connection, sale_id, status="inactive", with_primary_contact=False)

    with pytest.raises(IntegrityError):
        connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")


def test_terminated_sale_cannot_keep_assigned_dealer(connection: Connection) -> None:
    sale_id = _insert_sale(connection)
    _insert_dealer(connection, sale_id)
    connection.execute(update(Sale).where(Sale.id == sale_id).values(status="terminated"))

    with pytest.raises(IntegrityError):
        connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")


def test_active_dealer_requires_primary_active_contact(connection: Connection) -> None:
    sale_id = _insert_sale(connection)
    _insert_dealer(connection, sale_id, with_primary_contact=False)

    with pytest.raises(IntegrityError):
        connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")


def test_dealer_cannot_have_two_active_primary_contacts(connection: Connection) -> None:
    sale_id = _insert_sale(connection)
    dealer_id = _insert_dealer(connection, sale_id)

    with pytest.raises(IntegrityError):
        _insert_primary_contact(connection, dealer_id)


def test_business_rows_cannot_be_hard_deleted(connection: Connection) -> None:
    dealer_id = _insert_dealer(connection, _insert_sale(connection))
    opportunity_id = uuid.uuid4()
    connection.execute(
        insert(Opportunity).values(**_opportunity_values(dealer_id, id=opportunity_id))
    )
    connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")

    with pytest.raises(IntegrityError):
        connection.execute(delete(Opportunity).where(Opportunity.id == opportunity_id))


@pytest.mark.parametrize(
    "overrides",
    [
        {"status": "won", "actual_value": None, "closed_at": datetime.now(UTC)},
        {"status": "won", "actual_value": Decimal("900.00"), "closed_at": None},
        {"status": "lost", "closed_at": datetime.now(UTC), "lost_reason": None},
        {"status": "lost", "closed_at": None, "lost_reason": "No budget"},
        {"status": "new", "actual_value": Decimal("1.00")},
        {"status": "qualified", "closed_at": datetime.now(UTC)},
        {"status": "proposal", "lost_reason": "Not closed"},
    ],
)
def test_invalid_opportunity_state_is_rejected(
    connection: Connection, overrides: dict[str, object]
) -> None:
    dealer_id = _insert_dealer(connection, _insert_sale(connection))
    connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")

    with pytest.raises(IntegrityError):
        connection.execute(
            insert(Opportunity).values(**_opportunity_values(dealer_id, **overrides))
        )


@pytest.mark.parametrize(
    "overrides",
    [
        {"status": "new"},
        {"status": "won", "actual_value": Decimal("900.00"), "closed_at": datetime.now(UTC)},
        {"status": "lost", "closed_at": datetime.now(UTC), "lost_reason": "No budget"},
    ],
)
def test_valid_opportunity_state_is_accepted(
    connection: Connection, overrides: dict[str, object]
) -> None:
    dealer_id = _insert_dealer(connection, _insert_sale(connection))
    connection.execute(insert(Opportunity).values(**_opportunity_values(dealer_id, **overrides)))
    connection.exec_driver_sql("SET CONSTRAINTS ALL IMMEDIATE")
