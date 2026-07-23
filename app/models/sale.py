from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, SmallInteger, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.dealer import Dealer


class Sale(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "sales"
    __table_args__ = (
        CheckConstraint(
            "name = btrim(name) AND char_length(name) BETWEEN 1 AND 150", name="ck_sales_name"
        ),
        CheckConstraint(
            "email = btrim(email) AND email = lower(email)",
            name="ck_sales_email_normalized",
        ),
        CheckConstraint(
            "experience_years IS NULL OR experience_years BETWEEN 0 AND 70",
            name="ck_sales_experience_years",
        ),
        CheckConstraint(
            "status IN ('active', 'inactive', 'terminated')",
            name="ck_sales_status",
        ),
        Index("uq_sales_email_normalized", "email", unique=True),
    )

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(320), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(30))
    area: Mapped[str | None] = mapped_column(String(100))
    experience_years: Mapped[int | None] = mapped_column(SmallInteger)
    role: Mapped[str | None] = mapped_column(String(50))
    gender: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default=text("'active'"),
        index=True,
    )

    dealers: Mapped[list["Dealer"]] = relationship(back_populates="sale", lazy="raise")
