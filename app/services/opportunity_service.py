from datetime import datetime
from decimal import Decimal

from app.models.constants import OPPORTUNITY_STATUSES

OPEN_OPPORTUNITY_STATUSES = frozenset({"new", "qualified", "proposal", "negotiation"})
ALLOWED_TRANSITIONS = {
    "new": frozenset({"qualified"}),
    "qualified": frozenset({"proposal"}),
    "proposal": frozenset({"negotiation"}),
    "negotiation": frozenset({"won", "lost"}),
    "won": frozenset(),
    "lost": frozenset(),
}


class InvalidOpportunityStateError(ValueError):
    """Raised when status-dependent Opportunity fields are inconsistent."""


class InvalidOpportunityTransitionError(ValueError):
    """Raised when an Opportunity status transition is not one-way and sequential."""


def validate_opportunity_state(
    *,
    status: str,
    actual_value: Decimal | None,
    closed_at: datetime | None,
    lost_reason: str | None,
) -> None:
    if status not in OPPORTUNITY_STATUSES:
        raise InvalidOpportunityStateError(f"Unknown Opportunity status: {status}")

    if status == "won":
        if actual_value is None or actual_value < 0:
            raise InvalidOpportunityStateError("Won Opportunity requires non-negative actual_value")
        if closed_at is None:
            raise InvalidOpportunityStateError("Won Opportunity requires closed_at")
        if lost_reason is not None:
            raise InvalidOpportunityStateError("Won Opportunity cannot have lost_reason")
        return

    if status == "lost":
        if actual_value is not None:
            raise InvalidOpportunityStateError("Lost Opportunity cannot have actual_value")
        if closed_at is None:
            raise InvalidOpportunityStateError("Lost Opportunity requires closed_at")
        if lost_reason is None or not lost_reason.strip():
            raise InvalidOpportunityStateError("Lost Opportunity requires non-empty lost_reason")
        return

    if status in OPEN_OPPORTUNITY_STATUSES and any(
        value is not None for value in (actual_value, closed_at, lost_reason)
    ):
        raise InvalidOpportunityStateError(
            "Open Opportunity cannot have actual_value, closed_at, or lost_reason"
        )


def validate_opportunity_transition(current_status: str, next_status: str) -> None:
    if current_status not in ALLOWED_TRANSITIONS or next_status not in OPPORTUNITY_STATUSES:
        raise InvalidOpportunityTransitionError("Unknown Opportunity status")
    if next_status == current_status:
        return
    if next_status not in ALLOWED_TRANSITIONS[current_status]:
        raise InvalidOpportunityTransitionError(
            f"Invalid Opportunity transition: {current_status} -> {next_status}"
        )
