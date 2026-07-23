"""Import all ORM models so Alembic can discover one complete metadata graph."""

from app.models.dealer import Dealer
from app.models.dealer_contact import DealerContact
from app.models.dealer_product import DealerProduct
from app.models.opportunity import Opportunity
from app.models.product import Product
from app.models.sale import Sale

__all__ = [
    "Dealer",
    "DealerContact",
    "DealerProduct",
    "Opportunity",
    "Product",
    "Sale",
]
