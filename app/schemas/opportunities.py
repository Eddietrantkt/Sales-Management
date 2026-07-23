import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import Field, field_validator

from app.schemas.common import APIModel

OpportunityStatus = Literal["new", "qualified", "proposal", "negotiation", "won", "lost"]
OpenTransitionStatus = Literal["qualified", "proposal", "negotiation"]


class OpportunityCreate(APIModel):
    dealer_id: uuid.UUID
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    expected_value: Decimal = Field(gt=0, max_digits=18, decimal_places=2)
    expected_close_date: date

    @field_validator("title", "description")
    @classmethod
    def strip_strings(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None


class OpportunityUpdate(APIModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    expected_value: Decimal | None = Field(default=None, gt=0, max_digits=18, decimal_places=2)
    expected_close_date: date | None = None


class OpportunityTransition(APIModel):
    status: OpenTransitionStatus


class OpportunityCloseWon(APIModel):
    actual_value: Decimal = Field(ge=0, max_digits=18, decimal_places=2)
    closed_at: datetime | None = None


class OpportunityCloseLost(APIModel):
    lost_reason: str = Field(min_length=1)
    closed_at: datetime | None = None

    @field_validator("lost_reason")
    @classmethod
    def strip_reason(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("lost_reason cannot be blank")
        return stripped


class OpportunityResponse(APIModel):
    id: uuid.UUID
    dealer_id: uuid.UUID
    title: str
    description: str | None
    expected_value: Decimal
    actual_value: Decimal | None
    status: OpportunityStatus
    expected_close_date: date
    closed_at: datetime | None
    lost_reason: str | None
    created_at: datetime
    updated_at: datetime
