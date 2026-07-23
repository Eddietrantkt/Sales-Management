import uuid
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.dealer_contact import DealerContact
    from app.models.dealer_product import DealerProduct
    from app.models.opportunity import Opportunity
    from app.models.sale import Sale


class Dealer(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "dealers"
    __table_args__ = (
        CheckConstraint(
            "code = btrim(code) AND code = upper(code)", name="ck_dealers_code_normalized"
        ),
        CheckConstraint(
            "name = btrim(name) AND char_length(name) BETWEEN 1 AND 200",
            name="ck_dealers_name",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'suspended')",
            name="ck_dealers_status",
        ),
        Index("uq_dealers_code_normalized", "code", unique=True),
        Index("ix_dealers_status_sale_id", "status", "sale_id"),
    )

    sale_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sales.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(320), index=True)
    phone: Mapped[str | None] = mapped_column(String(30), index=True)
    address: Mapped[str | None] = mapped_column(Text)
    postcode: Mapped[str | None] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default=text("'active'"),
        index=True,
    )

    sale: Mapped["Sale"] = relationship(back_populates="dealers", lazy="raise")
    contacts: Mapped[list["DealerContact"]] = relationship(back_populates="dealer", lazy="raise")
    opportunities: Mapped[list["Opportunity"]] = relationship(back_populates="dealer", lazy="raise")
    dealer_products: Mapped[list["DealerProduct"]] = relationship(
        back_populates="dealer", lazy="raise"
    )
