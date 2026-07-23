import asyncio
import logging
import uuid
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.database import dispose_engine, get_session_factory
from app.core.logging import configure_logging
from app.models import Dealer, DealerContact, DealerProduct, Opportunity, Product, Sale


def demo_uuid(number: int) -> uuid.UUID:
    """Return readable, deterministic UUIDs reserved for local demo records."""
    return uuid.UUID(f"00000000-0000-4000-8000-{number:012d}")


SALE_IDS = tuple(demo_uuid(number) for number in (1, 9, 10, 11, 12))
DEALER_IDS = tuple(demo_uuid(number) for number in (2, 13, 14, 15, 16))
CONTACT_IDS = tuple(demo_uuid(number) for number in (3, 17, 18, 19, 20, 21, 22, 23, 24))
PRODUCT_IDS = tuple(demo_uuid(number) for number in (4, 5, 25, 26))
OPPORTUNITY_IDS = tuple(demo_uuid(number) for number in (6, 7, 8, 27, 28, 29, 30, 31, 32, 33))

# Backwards-compatible aliases used by earlier seed documentation.
SALE_ID = SALE_IDS[0]
DEALER_ID = DEALER_IDS[0]
CONTACT_ID = CONTACT_IDS[0]

DEMO_COUNTS = {
    "sales": len(SALE_IDS),
    "dealers": len(DEALER_IDS),
    "dealer_contacts": len(CONTACT_IDS),
    "products": len(PRODUCT_IDS),
    "opportunities": len(OPPORTUNITY_IDS),
}

logger = logging.getLogger(__name__)


async def seed_session(
    session: AsyncSession,
    *,
    today: date | None = None,
    closed_at: datetime | None = None,
) -> None:
    """Insert deterministic demo rows; existing seed primary keys are left unchanged."""
    seed_date = today or date.today()
    seed_closed_at = closed_at or datetime.now(UTC)

    await session.execute(
        insert(Sale)
        .values(
            [
                {
                    "id": SALE_IDS[0],
                    "name": "An Nguyen",
                    "email": "an.nguyen@example.com",
                    "phone": "+84900000001",
                    "area": "Ho Chi Minh City",
                    "experience_years": 5,
                    "role": "Sales Executive",
                    "gender": "male",
                    "status": "active",
                },
                {
                    "id": SALE_IDS[1],
                    "name": "Linh Tran",
                    "email": "linh.tran@example.com",
                    "phone": "+84900000009",
                    "area": "Ha Noi",
                    "experience_years": 8,
                    "role": "Senior Sales Executive",
                    "gender": "female",
                    "status": "active",
                },
                {
                    "id": SALE_IDS[2],
                    "name": "Minh Le",
                    "email": "minh.le@example.com",
                    "phone": "+84900000010",
                    "area": "Da Nang",
                    "experience_years": 3,
                    "role": "Sales Executive",
                    "gender": "male",
                    "status": "active",
                },
                {
                    "id": SALE_IDS[3],
                    "name": "Ha Pham",
                    "email": "ha.pham@example.com",
                    "phone": "+84900000011",
                    "area": "Can Tho",
                    "experience_years": 6,
                    "role": "Sales Executive",
                    "gender": "female",
                    "status": "inactive",
                },
                {
                    "id": SALE_IDS[4],
                    "name": "Quang Do",
                    "email": "quang.do@example.com",
                    "phone": "+84900000012",
                    "area": "Hai Phong",
                    "experience_years": 10,
                    "role": "Former Sales Executive",
                    "gender": "male",
                    "status": "terminated",
                },
            ]
        )
        .on_conflict_do_nothing(index_elements=[Sale.id])
    )

    await session.execute(
        insert(Dealer)
        .values(
            [
                {
                    "id": DEALER_IDS[0],
                    "sale_id": SALE_IDS[0],
                    "code": "DLR-HCM-001",
                    "name": "Saigon Mobility",
                    "email": "hello@saigon-mobility.example",
                    "phone": "+842800000002",
                    "address": "District 1, Ho Chi Minh City",
                    "postcode": "700000",
                    "status": "active",
                },
                {
                    "id": DEALER_IDS[1],
                    "sale_id": SALE_IDS[1],
                    "code": "DLR-HN-001",
                    "name": "Red River Distribution",
                    "email": "sales@red-river.example",
                    "phone": "+842400000013",
                    "address": "Cau Giay, Ha Noi",
                    "postcode": "100000",
                    "status": "active",
                },
                {
                    "id": DEALER_IDS[2],
                    "sale_id": SALE_IDS[1],
                    "code": "DLR-HN-002",
                    "name": "Capital Retail Group",
                    "email": "contact@capital-retail.example",
                    "phone": "+842400000014",
                    "address": "Long Bien, Ha Noi",
                    "postcode": "100000",
                    "status": "active",
                },
                {
                    "id": DEALER_IDS[3],
                    "sale_id": SALE_IDS[2],
                    "code": "DLR-DN-001",
                    "name": "Central Coast Trading",
                    "email": "office@central-coast.example",
                    "phone": "+842360000015",
                    "address": "Hai Chau, Da Nang",
                    "postcode": "550000",
                    "status": "active",
                },
                {
                    "id": DEALER_IDS[4],
                    "sale_id": SALE_IDS[2],
                    "code": "DLR-DN-002",
                    "name": "Son Tra Outlet",
                    "email": "admin@son-tra.example",
                    "phone": "+842360000016",
                    "address": "Son Tra, Da Nang",
                    "postcode": "550000",
                    "status": "suspended",
                },
            ]
        )
        .on_conflict_do_nothing(index_elements=[Dealer.id])
    )

    await session.execute(
        insert(DealerContact)
        .values(
            [
                {
                    "id": CONTACT_IDS[0],
                    "dealer_id": DEALER_IDS[0],
                    "name": "Bao Vo",
                    "role": "owner",
                    "email": "bao.vo@example.com",
                    "phone": "+84910000003",
                    "gender": "male",
                    "is_primary": True,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[1],
                    "dealer_id": DEALER_IDS[0],
                    "name": "Mai Ho",
                    "role": "manager",
                    "email": "mai.ho@example.com",
                    "phone": None,
                    "gender": "female",
                    "is_primary": False,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[2],
                    "dealer_id": DEALER_IDS[1],
                    "name": "Tuan Bui",
                    "role": "director",
                    "email": "tuan.bui@example.com",
                    "phone": "+84910000018",
                    "gender": "male",
                    "is_primary": True,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[3],
                    "dealer_id": DEALER_IDS[2],
                    "name": "Nga Dao",
                    "role": "owner",
                    "email": "nga.dao@example.com",
                    "phone": "+84910000019",
                    "gender": "female",
                    "is_primary": True,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[4],
                    "dealer_id": DEALER_IDS[2],
                    "name": "Khanh Phan",
                    "role": "supervisor",
                    "email": None,
                    "phone": "+84910000020",
                    "gender": None,
                    "is_primary": False,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[5],
                    "dealer_id": DEALER_IDS[3],
                    "name": "Vy Nguyen",
                    "role": "manager",
                    "email": "vy.nguyen@example.com",
                    "phone": "+84910000021",
                    "gender": "female",
                    "is_primary": True,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[6],
                    "dealer_id": DEALER_IDS[3],
                    "name": "Nam Truong",
                    "role": "supervisor",
                    "email": "nam.truong@example.com",
                    "phone": None,
                    "gender": "male",
                    "is_primary": False,
                    "status": "active",
                },
                {
                    "id": CONTACT_IDS[7],
                    "dealer_id": DEALER_IDS[3],
                    "name": "Old Contact",
                    "role": "other",
                    "email": "old.contact@example.com",
                    "phone": None,
                    "gender": None,
                    "is_primary": False,
                    "status": "inactive",
                },
                {
                    "id": CONTACT_IDS[8],
                    "dealer_id": DEALER_IDS[4],
                    "name": "Suspended Contact",
                    "role": "manager",
                    "email": "suspended.contact@example.com",
                    "phone": None,
                    "gender": None,
                    "is_primary": False,
                    "status": "inactive",
                },
            ]
        )
        .on_conflict_do_nothing(index_elements=[DealerContact.id])
    )

    await session.execute(
        insert(Product)
        .values(
            [
                {
                    "id": PRODUCT_IDS[0],
                    "code": "PROD-ANALYTICS",
                    "name": "Analytics Suite",
                    "status": "active",
                },
                {
                    "id": PRODUCT_IDS[1],
                    "code": "PROD-AUTOMATION",
                    "name": "Workflow Automation",
                    "status": "active",
                },
                {
                    "id": PRODUCT_IDS[2],
                    "code": "PROD-DATA",
                    "name": "Data Platform",
                    "status": "active",
                },
                {
                    "id": PRODUCT_IDS[3],
                    "code": "PROD-LEGACY",
                    "name": "Legacy Connector",
                    "status": "inactive",
                },
            ]
        )
        .on_conflict_do_nothing(index_elements=[Product.id])
    )

    await session.execute(
        insert(DealerProduct)
        .values(
            [
                {
                    "dealer_id": DEALER_IDS[0],
                    "product_id": PRODUCT_IDS[0],
                    "note": "Primary analytics offer",
                },
                {
                    "dealer_id": DEALER_IDS[0],
                    "product_id": PRODUCT_IDS[1],
                    "note": "Expansion candidate",
                },
                {"dealer_id": DEALER_IDS[1], "product_id": PRODUCT_IDS[1], "note": "Current focus"},
                {"dealer_id": DEALER_IDS[1], "product_id": PRODUCT_IDS[2], "note": None},
                {"dealer_id": DEALER_IDS[2], "product_id": PRODUCT_IDS[0], "note": None},
                {"dealer_id": DEALER_IDS[3], "product_id": PRODUCT_IDS[1], "note": "Pilot"},
                {"dealer_id": DEALER_IDS[3], "product_id": PRODUCT_IDS[2], "note": "Discovery"},
                {
                    "dealer_id": DEALER_IDS[4],
                    "product_id": PRODUCT_IDS[3],
                    "note": "Retained for reference",
                },
            ]
        )
        .on_conflict_do_nothing(index_elements=[DealerProduct.dealer_id, DealerProduct.product_id])
    )

    opportunity_rows = [
        (
            OPPORTUNITY_IDS[0],
            DEALER_IDS[0],
            "Fleet analytics rollout",
            "new",
            "150000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[1],
            DEALER_IDS[0],
            "Branch reporting upgrade",
            "won",
            "200000.00",
            "195000.00",
            None,
        ),
        (
            OPPORTUNITY_IDS[2],
            DEALER_IDS[0],
            "Legacy migration",
            "lost",
            "100000.00",
            None,
            "Customer selected another option",
        ),
        (
            OPPORTUNITY_IDS[3],
            DEALER_IDS[1],
            "North region automation",
            "qualified",
            "85000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[4],
            DEALER_IDS[1],
            "Distribution data platform",
            "proposal",
            "320000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[5],
            DEALER_IDS[2],
            "Retail workflow pilot",
            "negotiation",
            "120000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[6],
            DEALER_IDS[2],
            "Store performance dashboard",
            "new",
            "65000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[7],
            DEALER_IDS[3],
            "Central inventory insights",
            "qualified",
            "180000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[8],
            DEALER_IDS[3],
            "Partner onboarding automation",
            "negotiation",
            "95000.00",
            None,
            None,
        ),
        (
            OPPORTUNITY_IDS[9],
            DEALER_IDS[0],
            "Executive analytics workspace",
            "proposal",
            "240000.00",
            None,
            None,
        ),
    ]
    await session.execute(
        insert(Opportunity)
        .values(
            [
                {
                    "id": opportunity_id,
                    "dealer_id": dealer_id,
                    "title": title,
                    "description": f"Deterministic demo record for {title.lower()}.",
                    "expected_value": Decimal(expected_value),
                    "actual_value": Decimal(actual_value) if actual_value is not None else None,
                    "status": status,
                    "expected_close_date": seed_date + timedelta(days=15 + index * 5),
                    "closed_at": seed_closed_at if status in {"won", "lost"} else None,
                    "lost_reason": lost_reason,
                }
                for index, (
                    opportunity_id,
                    dealer_id,
                    title,
                    status,
                    expected_value,
                    actual_value,
                    lost_reason,
                ) in enumerate(opportunity_rows)
            ]
        )
        .on_conflict_do_nothing(index_elements=[Opportunity.id])
    )


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    try:
        async with get_session_factory()() as session, session.begin():
            await seed_session(session)
        logger.info("seed_completed", extra={"demo_counts": DEMO_COUNTS})
    finally:
        await dispose_engine()


if __name__ == "__main__":
    asyncio.run(main())
