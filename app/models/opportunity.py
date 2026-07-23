import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.dealer import Dealer


class Opportunity(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "opportunities"
    __table_args__ = (
        CheckConstraint(
            "title = btrim(title) AND char_length(title) BETWEEN 1 AND 200",
            name="ck_opportunities_title",
        ),
        CheckConstraint("expected_value > 0", name="ck_opportunities_expected_value"),
        CheckConstraint(
            "(status = 'won' AND actual_value IS NOT NULL AND actual_value >= 0) "
            "OR (status <> 'won' AND actual_value IS NULL)",
            name="ck_opportunities_actual_value",
        ),
        CheckConstraint(
            "status IN ('new', 'qualified', 'proposal', 'negotiation', 'won', 'lost')",
            name="ck_opportunities_status",
        ),
        CheckConstraint(
            "(status IN ('won', 'lost') AND closed_at IS NOT NULL) "
            "OR (status NOT IN ('won', 'lost') AND closed_at IS NULL)",
            name="ck_opportunities_closed_at",
        ),
        CheckConstraint(
            "(status = 'lost' AND lost_reason IS NOT NULL AND btrim(lost_reason) <> '') "
            "OR (status <> 'lost' AND lost_reason IS NULL)",
            name="ck_opportunities_lost_reason",
        ),
        CheckConstraint(
            "expected_close_date >= created_at::date",
            name="ck_opportunities_expected_close_date",
        ),
        Index("ix_opportunities_dealer_status", "dealer_id", "status"),
        Index("ix_opportunities_status_expected_close_date", "status", "expected_close_date"),
        Index("ix_opportunities_status_closed_at", "status", "closed_at"),
    )

    dealer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dealers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text)
    expected_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    actual_value: Mapped[Decimal | None] = mapped_column(Numeric(18, 2))
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="new",
        server_default=text("'new'"),
    )
    expected_close_date: Mapped[date] = mapped_column(Date, nullable=False)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lost_reason: Mapped[str | None] = mapped_column(Text)

    dealer: Mapped["Dealer"] = relationship(back_populates="opportunities", lazy="raise")
