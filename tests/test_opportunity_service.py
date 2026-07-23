from datetime import UTC, datetime
from decimal import Decimal

import pytest

from app.services.opportunity_service import (
    InvalidOpportunityStateError,
    InvalidOpportunityTransitionError,
    validate_opportunity_state,
    validate_opportunity_transition,
)

CLOSED_AT = datetime(2026, 7, 22, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    ("status", "actual_value", "closed_at", "lost_reason"),
    [
        ("new", None, None, None),
        ("qualified", None, None, None),
        ("proposal", None, None, None),
        ("negotiation", None, None, None),
        ("won", Decimal("0.00"), CLOSED_AT, None),
        ("lost", None, CLOSED_AT, "No budget"),
    ],
)
def test_valid_opportunity_states(
    status: str,
    actual_value: Decimal | None,
    closed_at: datetime | None,
    lost_reason: str | None,
) -> None:
    validate_opportunity_state(
        status=status,
        actual_value=actual_value,
        closed_at=closed_at,
        lost_reason=lost_reason,
    )


@pytest.mark.parametrize(
    ("status", "actual_value", "closed_at", "lost_reason"),
    [
        ("won", None, CLOSED_AT, None),
        ("won", Decimal("1.00"), None, None),
        ("won", Decimal("1.00"), CLOSED_AT, "Not applicable"),
        ("lost", Decimal("1.00"), CLOSED_AT, "No budget"),
        ("lost", None, None, "No budget"),
        ("lost", None, CLOSED_AT, "  "),
        ("new", Decimal("1.00"), None, None),
        ("qualified", None, CLOSED_AT, None),
        ("proposal", None, None, "Not closed"),
    ],
)
def test_invalid_opportunity_states(
    status: str,
    actual_value: Decimal | None,
    closed_at: datetime | None,
    lost_reason: str | None,
) -> None:
    with pytest.raises(InvalidOpportunityStateError):
        validate_opportunity_state(
            status=status,
            actual_value=actual_value,
            closed_at=closed_at,
            lost_reason=lost_reason,
        )


@pytest.mark.parametrize(
    ("current_status", "next_status"),
    [
        ("new", "qualified"),
        ("qualified", "proposal"),
        ("proposal", "negotiation"),
        ("negotiation", "won"),
        ("negotiation", "lost"),
        ("won", "won"),
    ],
)
def test_valid_opportunity_transitions(current_status: str, next_status: str) -> None:
    validate_opportunity_transition(current_status, next_status)


@pytest.mark.parametrize(
    ("current_status", "next_status"),
    [
        ("new", "proposal"),
        ("qualified", "won"),
        ("won", "negotiation"),
        ("lost", "new"),
    ],
)
def test_invalid_opportunity_transitions(current_status: str, next_status: str) -> None:
    with pytest.raises(InvalidOpportunityTransitionError):
        validate_opportunity_transition(current_status, next_status)
