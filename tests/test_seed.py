import re
from datetime import UTC, date, datetime

import pytest
from sqlalchemy.dialects import postgresql

from scripts.seed import DEMO_COUNTS, seed_session


def compiled_rows(parameters: dict[str, object]) -> list[dict[str, object]]:
    rows: dict[int, dict[str, object]] = {}
    for key, value in parameters.items():
        match = re.fullmatch(r"(.+)_m(\d+)", key)
        if match:
            field, index = match.groups()
            rows.setdefault(int(index), {})[field] = value
    return [rows[index] for index in sorted(rows)]


class CompilingSession:
    def __init__(self) -> None:
        self.statements: list[str] = []
        self.parameters: list[dict[str, object]] = []

    async def execute(self, statement: object) -> None:
        compiled = statement.compile(dialect=postgresql.dialect())  # type: ignore[attr-defined]
        self.statements.append(str(compiled))
        self.parameters.append(compiled.params)


@pytest.mark.asyncio
async def test_seed_statements_are_postgresql_idempotent_upserts() -> None:
    session = CompilingSession()

    await seed_session(
        session,  # type: ignore[arg-type]
        today=date(2026, 7, 22),
        closed_at=datetime(2026, 7, 22, 12, tzinfo=UTC),
    )

    assert len(session.statements) == 6
    assert all("ON CONFLICT" in statement for statement in session.statements)
    assert all("DO NOTHING" in statement for statement in session.statements)
    assert DEMO_COUNTS == {
        "sales": 5,
        "dealers": 5,
        "dealer_contacts": 9,
        "products": 4,
        "opportunities": 10,
    }

    opportunity_statement = session.statements[-1]
    opportunity_parameters = session.parameters[-1]
    assert "actual_value" in opportunity_statement
    assert "closed_at" in opportunity_statement
    assert "lost_reason" in opportunity_statement
    assert opportunity_parameters["actual_value_m1"] == 195000
    assert opportunity_parameters["closed_at_m1"] == datetime(2026, 7, 22, 12, tzinfo=UTC)
    assert opportunity_parameters["lost_reason_m2"] == "Customer selected another option"
    opportunity_statuses = [
        value for key, value in opportunity_parameters.items() if key.startswith("status_m")
    ]
    assert opportunity_statuses == [
        "new",
        "won",
        "lost",
        "qualified",
        "proposal",
        "negotiation",
        "new",
        "qualified",
        "negotiation",
        "proposal",
    ]

    sales = compiled_rows(session.parameters[0])
    dealers = compiled_rows(session.parameters[1])
    contacts = compiled_rows(session.parameters[2])
    opportunities = compiled_rows(session.parameters[5])

    active_sale_ids = {row["id"] for row in sales if row["status"] == "active"}
    assert all(row["sale_id"] in active_sale_ids for row in dealers)

    active_dealer_ids = {row["id"] for row in dealers if row["status"] == "active"}
    for dealer_id in active_dealer_ids:
        primary_contacts = [
            row
            for row in contacts
            if row["dealer_id"] == dealer_id
            and row["status"] == "active"
            and row["is_primary"] is True
        ]
        assert len(primary_contacts) == 1

    for opportunity in opportunities:
        assert opportunity["dealer_id"] in active_dealer_ids
        if opportunity["status"] == "won":
            assert opportunity["actual_value"] is not None
            assert opportunity["closed_at"] is not None
            assert opportunity["lost_reason"] is None
        elif opportunity["status"] == "lost":
            assert opportunity["actual_value"] is None
            assert opportunity["closed_at"] is not None
            assert opportunity["lost_reason"]
        else:
            assert opportunity["actual_value"] is None
            assert opportunity["closed_at"] is None
            assert opportunity["lost_reason"] is None
