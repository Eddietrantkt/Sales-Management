import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.dealer import Dealer


class DealerContact(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "dealer_contacts"
    __table_args__ = (
        CheckConstraint(
            "name = btrim(name) AND char_length(name) BETWEEN 1 AND 150",
            name="ck_dealer_contacts_name",
        ),
        CheckConstraint(
            "role IN ('owner', 'director', 'supervisor', 'manager', 'other')",
            name="ck_dealer_contacts_role",
        ),
        CheckConstraint(
            "btrim(coalesce(email, '')) <> '' OR btrim(coalesce(phone, '')) <> ''",
            name="ck_dealer_contacts_contactable",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive')",
            name="ck_dealer_contacts_status",
        ),
        Index("ix_dealer_contacts_dealer_role", "dealer_id", "role"),
        Index(
            "uq_dealer_contacts_active_primary_per_dealer",
            "dealer_id",
            unique=True,
            postgresql_where=text("is_primary AND status = 'active'"),
        ),
    )

    dealer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("dealers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="manager",
        server_default=text("'manager'"),
    )
    email: Mapped[str | None] = mapped_column(String(320))
    phone: Mapped[str | None] = mapped_column(String(30))
    gender: Mapped[str | None] = mapped_column(String(30))
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default=text("'active'"),
        index=True,
    )

    dealer: Mapped["Dealer"] = relationship(back_populates="contacts", lazy="raise")
