from sqlalchemy import inspect

from app.models import Dealer, DealerContact, DealerProduct, Opportunity, Product, Sale
from app.models.base import Base


def test_metadata_contains_only_documented_crm_tables() -> None:
    assert set(Base.metadata.tables) == {
        "sales",
        "dealers",
        "dealer_contacts",
        "opportunities",
        "products",
        "dealer_products",
    }


def test_tables_contain_exactly_the_documented_columns() -> None:
    expected_columns = {
        "sales": {
            "id",
            "name",
            "email",
            "phone",
            "area",
            "experience_years",
            "role",
            "gender",
            "status",
            "created_at",
            "updated_at",
        },
        "dealers": {
            "id",
            "sale_id",
            "code",
            "name",
            "email",
            "phone",
            "address",
            "postcode",
            "status",
            "created_at",
            "updated_at",
        },
        "dealer_contacts": {
            "id",
            "dealer_id",
            "name",
            "role",
            "email",
            "phone",
            "gender",
            "is_primary",
            "status",
            "created_at",
            "updated_at",
        },
        "opportunities": {
            "id",
            "dealer_id",
            "title",
            "description",
            "expected_value",
            "actual_value",
            "status",
            "expected_close_date",
            "closed_at",
            "lost_reason",
            "created_at",
            "updated_at",
        },
        "products": {"id", "code", "name", "status", "created_at", "updated_at"},
        "dealer_products": {
            "dealer_id",
            "product_id",
            "note",
            "created_at",
            "updated_at",
        },
    }

    actual_columns = {
        table_name: set(table.columns.keys()) for table_name, table in Base.metadata.tables.items()
    }
    assert actual_columns == expected_columns


def test_dealer_product_has_documented_composite_primary_key() -> None:
    assert [column.name for column in DealerProduct.__table__.primary_key.columns] == [
        "dealer_id",
        "product_id",
    ]


def test_entity_primary_keys_have_database_generated_uuid_defaults() -> None:
    for model in (Sale, Dealer, DealerContact, Opportunity, Product):
        assert str(model.__table__.c.id.server_default.arg) == "gen_random_uuid()"


def test_all_documented_foreign_keys_restrict_hard_delete() -> None:
    expected_foreign_keys = {
        ("dealers", "sale_id", "sales.id"),
        ("dealer_contacts", "dealer_id", "dealers.id"),
        ("opportunities", "dealer_id", "dealers.id"),
        ("dealer_products", "dealer_id", "dealers.id"),
        ("dealer_products", "product_id", "products.id"),
    }
    actual_foreign_keys = set()

    for table in Base.metadata.tables.values():
        for foreign_key in table.foreign_keys:
            actual_foreign_keys.add(
                (table.name, foreign_key.parent.name, foreign_key.target_fullname)
            )
            assert foreign_key.ondelete == "RESTRICT"

    assert actual_foreign_keys == expected_foreign_keys


def test_relationships_do_not_enable_cascading_hard_delete() -> None:
    for model in (Sale, Dealer, DealerContact, Opportunity, Product, DealerProduct):
        for relationship in inspect(model).relationships:
            assert "delete" not in relationship.cascade
            assert "delete-orphan" not in relationship.cascade


def test_required_database_constraints_and_indexes_are_present() -> None:
    constraint_names = {
        constraint.name
        for table in Base.metadata.tables.values()
        for constraint in table.constraints
    }
    index_names = {index.name for table in Base.metadata.tables.values() for index in table.indexes}

    assert {
        "ck_opportunities_actual_value",
        "ck_opportunities_closed_at",
        "ck_opportunities_lost_reason",
    } <= constraint_names
    assert {
        "uq_sales_email_normalized",
        "uq_dealers_code_normalized",
        "uq_products_code_normalized",
        "uq_dealer_contacts_active_primary_per_dealer",
        "ix_dealers_status_sale_id",
        "ix_opportunities_dealer_status",
        "ix_opportunities_status_expected_close_date",
        "ix_opportunities_status_closed_at",
    } <= index_names


def test_no_out_of_scope_ownership_or_history_columns_exist() -> None:
    disallowed_columns = {
        "owner_sale_id",
        "responsible_sale_id",
        "parent_opportunity_id",
    }
    for model in (Sale, Dealer, DealerContact, Opportunity, Product, DealerProduct):
        assert not (set(model.__table__.columns.keys()) & disallowed_columns)
