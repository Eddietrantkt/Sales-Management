from pathlib import Path

MIGRATION_PATH = (
    Path(__file__).parents[1] / "alembic" / "versions" / "20260722_0001_initial_crm_schema.py"
)


def test_initial_migration_contains_required_cross_table_guards() -> None:
    migration = MIGRATION_PATH.read_text(encoding="utf-8")

    assert "prevent_sale_termination_with_dealers" in migration
    assert "prevent_business_hard_delete" in migration
    assert migration.count("_prevent_hard_delete") >= 2
    assert "ensure_dealer_references_active_sale" in migration
    assert "ensure_dealer_row_has_primary_contact" in migration
    assert "ensure_contact_dealer_has_primary_contact" in migration
    assert "uq_dealer_contacts_active_primary_per_dealer" in migration
    assert "enforce_opportunity_status_transition" in migration
    assert "USING ERRCODE = '23514'" in migration


def test_initial_migration_has_no_out_of_scope_parent_or_delete_cascade() -> None:
    migration = MIGRATION_PATH.read_text(encoding="utf-8").lower()

    assert "parent_opportunity_id" not in migration
    assert "on delete cascade" not in migration
    assert migration.count("on delete restrict") == 5
