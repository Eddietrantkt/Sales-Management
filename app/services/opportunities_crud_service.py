import uuid
from datetime import UTC, date, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import BusinessRuleError, NotFoundError
from app.models.opportunity import Opportunity
from app.repositories.dealer_repository import DealerRepository
from app.repositories.opportunity_repository import OpportunityRepository
from app.schemas.common import Page
from app.schemas.opportunities import (
    OpportunityCloseLost,
    OpportunityCloseWon,
    OpportunityCreate,
    OpportunityResponse,
    OpportunityTransition,
    OpportunityUpdate,
)
from app.services.opportunity_service import (
    OPEN_OPPORTUNITY_STATUSES,
    InvalidOpportunityTransitionError,
    validate_opportunity_state,
    validate_opportunity_transition,
)
from app.services.utils import raise_integrity_conflict


class OpportunityCRUDService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.repository = OpportunityRepository(session)
        self.dealers = DealerRepository(session)

    async def create(self, payload: OpportunityCreate) -> Opportunity:
        if payload.expected_close_date < datetime.now(UTC).date():
            raise BusinessRuleError("expected_close_date cannot be earlier than creation date")
        try:
            async with self.session.begin():
                dealer = await self.dealers.get(payload.dealer_id, for_update=True)
                if dealer is None:
                    raise NotFoundError("Dealer", payload.dealer_id)
                if dealer.status != "active":
                    raise BusinessRuleError("Opportunity can only be created for an active Dealer")
                opportunity = await self.repository.add(
                    Opportunity(**payload.model_dump(), status="new")
                )
                await self.session.flush()
                await self.session.refresh(opportunity)
            return opportunity
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def list(
        self,
        *,
        dealer_id: uuid.UUID | None,
        sale_id: uuid.UUID | None,
        status: str | None,
        expected_close_from: date | None,
        expected_close_to: date | None,
        limit: int,
        offset: int,
    ) -> Page[OpportunityResponse]:
        if expected_close_from and expected_close_to and expected_close_from > expected_close_to:
            raise BusinessRuleError("expected_close_from must not exceed expected_close_to")
        rows, total = await self.repository.list(
            dealer_id=dealer_id,
            sale_id=sale_id,
            status=status,
            expected_close_from=expected_close_from,
            expected_close_to=expected_close_to,
            limit=limit,
            offset=offset,
        )
        return Page(items=rows, total=total, limit=limit, offset=offset)

    async def get(self, opportunity_id: uuid.UUID) -> Opportunity:
        opportunity = await self.repository.get(opportunity_id)
        if opportunity is None:
            raise NotFoundError("Opportunity", opportunity_id)
        return opportunity

    async def update(self, opportunity_id: uuid.UUID, payload: OpportunityUpdate) -> Opportunity:
        try:
            async with self.session.begin():
                opportunity = await self.repository.get(opportunity_id, for_update=True)
                if opportunity is None:
                    raise NotFoundError("Opportunity", opportunity_id)
                if opportunity.status not in OPEN_OPPORTUNITY_STATUSES:
                    raise BusinessRuleError("Only open Opportunity can be updated")
                changes = payload.model_dump(exclude_unset=True)
                close_date = changes.get("expected_close_date")
                if close_date is not None and close_date < opportunity.created_at.date():
                    raise BusinessRuleError(
                        "expected_close_date cannot be earlier than creation date"
                    )
                for field, value in changes.items():
                    setattr(opportunity, field, value)
                await self.session.flush()
                await self.session.refresh(opportunity)
            return opportunity
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def transition(
        self, opportunity_id: uuid.UUID, payload: OpportunityTransition
    ) -> Opportunity:
        try:
            async with self.session.begin():
                opportunity = await self.repository.get(opportunity_id, for_update=True)
                if opportunity is None:
                    raise NotFoundError("Opportunity", opportunity_id)
                try:
                    validate_opportunity_transition(opportunity.status, payload.status)
                except InvalidOpportunityTransitionError as exc:
                    raise BusinessRuleError(str(exc)) from exc
                opportunity.status = payload.status
                await self.session.flush()
                await self.session.refresh(opportunity)
            return opportunity
        except IntegrityError as exc:
            raise_integrity_conflict(exc)

    async def close_won(
        self, opportunity_id: uuid.UUID, payload: OpportunityCloseWon
    ) -> Opportunity:
        return await self._close(
            opportunity_id,
            status="won",
            actual_value=payload.actual_value,
            closed_at=payload.closed_at or datetime.now(UTC),
            lost_reason=None,
        )

    async def close_lost(
        self, opportunity_id: uuid.UUID, payload: OpportunityCloseLost
    ) -> Opportunity:
        return await self._close(
            opportunity_id,
            status="lost",
            actual_value=None,
            closed_at=payload.closed_at or datetime.now(UTC),
            lost_reason=payload.lost_reason,
        )

    async def _close(
        self,
        opportunity_id: uuid.UUID,
        *,
        status: str,
        actual_value,
        closed_at: datetime,
        lost_reason: str | None,
    ) -> Opportunity:
        try:
            async with self.session.begin():
                opportunity = await self.repository.get(opportunity_id, for_update=True)
                if opportunity is None:
                    raise NotFoundError("Opportunity", opportunity_id)
                try:
                    validate_opportunity_transition(opportunity.status, status)
                except InvalidOpportunityTransitionError as exc:
                    raise BusinessRuleError(str(exc)) from exc
                validate_opportunity_state(
                    status=status,
                    actual_value=actual_value,
                    closed_at=closed_at,
                    lost_reason=lost_reason,
                )
                opportunity.status = status
                opportunity.actual_value = actual_value
                opportunity.closed_at = closed_at
                opportunity.lost_reason = lost_reason
                await self.session.flush()
                await self.session.refresh(opportunity)
            return opportunity
        except IntegrityError as exc:
            raise_integrity_conflict(exc)
