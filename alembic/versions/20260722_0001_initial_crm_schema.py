"""Create the CRM schema documented by DATA_DICTIONARY.md.

Revision ID: 20260722_0001
Revises:
Create Date: 2026-07-22 00:00:00
"""

from collections.abc import Sequence

from alembic import op

revision: str = "20260722_0001"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE sales (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(150) NOT NULL,
            email VARCHAR(320) NOT NULL,
            phone VARCHAR(30),
            area VARCHAR(100),
            experience_years SMALLINT,
            role VARCHAR(50),
            gender VARCHAR(30),
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_sales_name
                CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 150),
            CONSTRAINT ck_sales_email_normalized
                CHECK (email = btrim(email) AND email = lower(email)),
            CONSTRAINT ck_sales_experience_years
                CHECK (experience_years IS NULL OR experience_years BETWEEN 0 AND 70),
            CONSTRAINT ck_sales_status
                CHECK (status IN ('active', 'inactive', 'terminated'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_sales_email_normalized ON sales (email)")
    op.execute("CREATE INDEX ix_sales_status ON sales (status)")

    op.execute(
        """
        CREATE TABLE dealers (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            sale_id UUID NOT NULL REFERENCES sales(id) ON DELETE RESTRICT,
            code VARCHAR(50) NOT NULL,
            name VARCHAR(200) NOT NULL,
            email VARCHAR(320),
            phone VARCHAR(30),
            address TEXT,
            postcode VARCHAR(20),
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_dealers_code_normalized
                CHECK (code = btrim(code) AND code = upper(code)),
            CONSTRAINT ck_dealers_name
                CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 200),
            CONSTRAINT ck_dealers_status
                CHECK (status IN ('active', 'inactive', 'suspended'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_dealers_code_normalized ON dealers (code)")
    op.execute("CREATE INDEX ix_dealers_sale_id ON dealers (sale_id)")
    op.execute("CREATE INDEX ix_dealers_name ON dealers (name)")
    op.execute("CREATE INDEX ix_dealers_email ON dealers (email)")
    op.execute("CREATE INDEX ix_dealers_phone ON dealers (phone)")
    op.execute("CREATE INDEX ix_dealers_status ON dealers (status)")
    op.execute("CREATE INDEX ix_dealers_status_sale_id ON dealers (status, sale_id)")

    op.execute(
        """
        CREATE TABLE dealer_contacts (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            dealer_id UUID NOT NULL REFERENCES dealers(id) ON DELETE RESTRICT,
            name VARCHAR(150) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'manager',
            email VARCHAR(320),
            phone VARCHAR(30),
            gender VARCHAR(30),
            is_primary BOOLEAN NOT NULL DEFAULT FALSE,
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_dealer_contacts_name
                CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 150),
            CONSTRAINT ck_dealer_contacts_role
                CHECK (role IN ('owner', 'director', 'supervisor', 'manager', 'other')),
            CONSTRAINT ck_dealer_contacts_contactable
                CHECK (
                    btrim(coalesce(email, '')) <> ''
                    OR btrim(coalesce(phone, '')) <> ''
                ),
            CONSTRAINT ck_dealer_contacts_status
                CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE INDEX ix_dealer_contacts_dealer_id ON dealer_contacts (dealer_id)")
    op.execute("CREATE INDEX ix_dealer_contacts_dealer_role ON dealer_contacts (dealer_id, role)")
    op.execute("CREATE INDEX ix_dealer_contacts_status ON dealer_contacts (status)")
    op.execute(
        """
        CREATE UNIQUE INDEX uq_dealer_contacts_active_primary_per_dealer
        ON dealer_contacts (dealer_id)
        WHERE is_primary AND status = 'active'
        """
    )

    op.execute(
        """
        CREATE TABLE products (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            code VARCHAR(50) NOT NULL,
            name VARCHAR(200) NOT NULL,
            status VARCHAR(20) NOT NULL DEFAULT 'active',
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_products_code_normalized
                CHECK (code = btrim(code) AND code = upper(code)),
            CONSTRAINT ck_products_name
                CHECK (name = btrim(name) AND char_length(name) BETWEEN 1 AND 200),
            CONSTRAINT ck_products_status
                CHECK (status IN ('active', 'inactive'))
        )
        """
    )
    op.execute("CREATE UNIQUE INDEX uq_products_code_normalized ON products (code)")
    op.execute("CREATE INDEX ix_products_name ON products (name)")
    op.execute("CREATE INDEX ix_products_status ON products (status)")

    op.execute(
        """
        CREATE TABLE opportunities (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            dealer_id UUID NOT NULL REFERENCES dealers(id) ON DELETE RESTRICT,
            title VARCHAR(200) NOT NULL,
            description TEXT,
            expected_value NUMERIC(18,2) NOT NULL,
            actual_value NUMERIC(18,2),
            status VARCHAR(20) NOT NULL DEFAULT 'new',
            expected_close_date DATE NOT NULL,
            closed_at TIMESTAMPTZ,
            lost_reason TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT ck_opportunities_title
                CHECK (title = btrim(title) AND char_length(title) BETWEEN 1 AND 200),
            CONSTRAINT ck_opportunities_expected_value CHECK (expected_value > 0),
            CONSTRAINT ck_opportunities_actual_value
                CHECK (
                    (status = 'won' AND actual_value IS NOT NULL AND actual_value >= 0)
                    OR (status <> 'won' AND actual_value IS NULL)
                ),
            CONSTRAINT ck_opportunities_status
                CHECK (status IN ('new', 'qualified', 'proposal', 'negotiation', 'won', 'lost')),
            CONSTRAINT ck_opportunities_closed_at
                CHECK (
                    (status IN ('won', 'lost') AND closed_at IS NOT NULL)
                    OR (status NOT IN ('won', 'lost') AND closed_at IS NULL)
                ),
            CONSTRAINT ck_opportunities_lost_reason
                CHECK (
                    (status = 'lost' AND lost_reason IS NOT NULL AND btrim(lost_reason) <> '')
                    OR (status <> 'lost' AND lost_reason IS NULL)
                ),
            CONSTRAINT ck_opportunities_expected_close_date
                CHECK (expected_close_date >= created_at::date)
        )
        """
    )
    op.execute("CREATE INDEX ix_opportunities_title ON opportunities (title)")
    op.execute("CREATE INDEX ix_opportunities_dealer_status ON opportunities (dealer_id, status)")
    op.execute(
        "CREATE INDEX ix_opportunities_status_expected_close_date "
        "ON opportunities (status, expected_close_date)"
    )
    op.execute(
        "CREATE INDEX ix_opportunities_status_closed_at ON opportunities (status, closed_at)"
    )

    op.execute(
        """
        CREATE TABLE dealer_products (
            dealer_id UUID NOT NULL REFERENCES dealers(id) ON DELETE RESTRICT,
            product_id UUID NOT NULL REFERENCES products(id) ON DELETE RESTRICT,
            note TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
            CONSTRAINT pk_dealer_products PRIMARY KEY (dealer_id, product_id)
        )
        """
    )
    op.execute("CREATE INDEX ix_dealer_products_product_id ON dealer_products (product_id)")

    _create_integrity_functions_and_triggers()


def _create_integrity_functions_and_triggers() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_business_hard_delete()
        RETURNS TRIGGER AS $$
        BEGIN
            RAISE EXCEPTION 'Hard delete is not allowed for CRM business data'
                USING ERRCODE = '23514';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    for table_name in (
        "sales",
        "dealers",
        "dealer_contacts",
        "products",
        "opportunities",
        "dealer_products",
    ):
        op.execute(
            f"CREATE TRIGGER trg_{table_name}_prevent_hard_delete "
            f"BEFORE DELETE ON {table_name} "
            "FOR EACH ROW EXECUTE FUNCTION prevent_business_hard_delete()"
        )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION set_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    for table_name in (
        "sales",
        "dealers",
        "dealer_contacts",
        "products",
        "opportunities",
        "dealer_products",
    ):
        op.execute(
            f"CREATE TRIGGER trg_{table_name}_set_updated_at "
            f"BEFORE UPDATE ON {table_name} "
            "FOR EACH ROW EXECUTE FUNCTION set_updated_at()"
        )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION prevent_sale_termination_with_dealers()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.status = 'terminated' AND EXISTS (
                SELECT 1 FROM dealers WHERE sale_id = NEW.id
            ) THEN
                RAISE EXCEPTION 'Transfer all Dealers before terminating a Sale'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_sales_no_terminated_dealers
        AFTER UPDATE OF status ON sales
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION prevent_sale_termination_with_dealers()
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION ensure_dealer_references_active_sale()
        RETURNS TRIGGER AS $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM sales
                WHERE id = NEW.sale_id AND status <> 'active'
            ) THEN
                RAISE EXCEPTION 'A newly assigned Dealer requires an active Sale'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_dealers_active_sale
        AFTER INSERT OR UPDATE OF sale_id ON dealers
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION ensure_dealer_references_active_sale()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION ensure_dealer_row_has_primary_contact()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.status = 'active' AND NOT EXISTS (
                SELECT 1 FROM dealer_contacts AS dc
                WHERE dc.dealer_id = NEW.id
                  AND dc.status = 'active'
                  AND dc.is_primary = TRUE
            ) THEN
                RAISE EXCEPTION 'An active Dealer requires one active primary contact'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_dealers_primary_contact
        AFTER INSERT OR UPDATE OF status ON dealers
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION ensure_dealer_row_has_primary_contact()
        """
    )
    op.execute(
        """
        CREATE OR REPLACE FUNCTION ensure_contact_dealer_has_primary_contact()
        RETURNS TRIGGER AS $$
        DECLARE
            checked_dealer_id UUID;
        BEGIN
            IF TG_OP = 'UPDATE' AND OLD.dealer_id IS DISTINCT FROM NEW.dealer_id THEN
                IF EXISTS (
                    SELECT 1 FROM dealers AS d
                    WHERE d.id = OLD.dealer_id
                      AND d.status = 'active'
                      AND NOT EXISTS (
                          SELECT 1 FROM dealer_contacts AS dc
                          WHERE dc.dealer_id = d.id
                            AND dc.status = 'active'
                            AND dc.is_primary = TRUE
                      )
                ) THEN
                    RAISE EXCEPTION 'An active Dealer requires one active primary contact'
                        USING ERRCODE = '23514';
                END IF;
            END IF;

            IF TG_OP = 'DELETE' THEN
                checked_dealer_id := OLD.dealer_id;
            ELSE
                checked_dealer_id := NEW.dealer_id;
            END IF;
            IF EXISTS (
                SELECT 1 FROM dealers AS d
                WHERE d.id = checked_dealer_id
                  AND d.status = 'active'
                  AND NOT EXISTS (
                      SELECT 1 FROM dealer_contacts AS dc
                      WHERE dc.dealer_id = d.id
                        AND dc.status = 'active'
                        AND dc.is_primary = TRUE
                  )
            ) THEN
                RAISE EXCEPTION 'An active Dealer requires one active primary contact'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_dealer_contacts_primary_contact
        AFTER INSERT OR UPDATE OR DELETE ON dealer_contacts
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION ensure_contact_dealer_has_primary_contact()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION ensure_new_opportunity_has_active_dealer()
        RETURNS TRIGGER AS $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM dealers
                WHERE id = NEW.dealer_id AND status <> 'active'
            ) THEN
                RAISE EXCEPTION 'A new or transferred Opportunity requires an active Dealer'
                    USING ERRCODE = '23514';
            END IF;
            RETURN NULL;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_opportunities_active_dealer
        AFTER INSERT OR UPDATE OF dealer_id ON opportunities
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION ensure_new_opportunity_has_active_dealer()
        """
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION enforce_opportunity_status_transition()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.status = OLD.status THEN
                RETURN NEW;
            END IF;
            IF (OLD.status = 'new' AND NEW.status = 'qualified')
                OR (OLD.status = 'qualified' AND NEW.status = 'proposal')
                OR (OLD.status = 'proposal' AND NEW.status = 'negotiation')
                OR (OLD.status = 'negotiation' AND NEW.status IN ('won', 'lost')) THEN
                RETURN NEW;
            END IF;
            RAISE EXCEPTION 'Invalid Opportunity status transition: % to %', OLD.status, NEW.status
                USING ERRCODE = '23514';
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_opportunities_status_transition
        BEFORE UPDATE OF status ON opportunities
        FOR EACH ROW EXECUTE FUNCTION enforce_opportunity_status_transition()
        """
    )


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_opportunities_status_transition ON opportunities")
    op.execute("DROP FUNCTION IF EXISTS enforce_opportunity_status_transition()")
    op.execute("DROP TRIGGER IF EXISTS trg_opportunities_active_dealer ON opportunities")
    op.execute("DROP FUNCTION IF EXISTS ensure_new_opportunity_has_active_dealer()")
    op.execute("DROP TRIGGER IF EXISTS trg_dealer_contacts_primary_contact ON dealer_contacts")
    op.execute("DROP TRIGGER IF EXISTS trg_dealers_primary_contact ON dealers")
    op.execute("DROP FUNCTION IF EXISTS ensure_contact_dealer_has_primary_contact()")
    op.execute("DROP FUNCTION IF EXISTS ensure_dealer_row_has_primary_contact()")
    op.execute("DROP TRIGGER IF EXISTS trg_dealers_active_sale ON dealers")
    op.execute("DROP TRIGGER IF EXISTS trg_sales_no_terminated_dealers ON sales")
    op.execute("DROP FUNCTION IF EXISTS ensure_dealer_references_active_sale()")
    op.execute("DROP FUNCTION IF EXISTS prevent_sale_termination_with_dealers()")

    for table_name in (
        "dealer_products",
        "opportunities",
        "products",
        "dealer_contacts",
        "dealers",
        "sales",
    ):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table_name}_prevent_hard_delete ON {table_name}")
    op.execute("DROP FUNCTION IF EXISTS prevent_business_hard_delete()")

    for table_name in (
        "dealer_products",
        "opportunities",
        "products",
        "dealer_contacts",
        "dealers",
        "sales",
    ):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table_name}_set_updated_at ON {table_name}")
    op.execute("DROP FUNCTION IF EXISTS set_updated_at()")

    op.execute("DROP TABLE dealer_products")
    op.execute("DROP TABLE opportunities")
    op.execute("DROP TABLE products")
    op.execute("DROP TABLE dealer_contacts")
    op.execute("DROP TABLE dealers")
    op.execute("DROP TABLE sales")
