from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.dealer_product import DealerProduct


class Product(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint(
            "code = btrim(code) AND code = upper(code)", name="ck_products_code_normalized"
        ),
        CheckConstraint(
            "name = btrim(name) AND char_length(name) BETWEEN 1 AND 200",
            name="ck_products_name",
        ),
        CheckConstraint("status IN ('active', 'inactive')", name="ck_products_status"),
        Index("uq_products_code_normalized", "code", unique=True),
    )

    code: Mapped[str] = mapped_column(String(50), nullable=False)
    name: Mapped[str] = mapped_column(String(200), nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
        server_default=text("'active'"),
        index=True,
    )

    dealer_products: Mapped[list["DealerProduct"]] = relationship(
        back_populates="product", lazy="raise"
    )
