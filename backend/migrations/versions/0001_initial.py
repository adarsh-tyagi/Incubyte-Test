"""Initial PayScope schema."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.execute("""
        CREATE TABLE employees (
            id SERIAL NOT NULL,
            code VARCHAR NOT NULL,
            email VARCHAR NOT NULL,
            name VARCHAR NOT NULL,
            country VARCHAR NOT NULL,
            department VARCHAR NOT NULL,
            job_title VARCHAR NOT NULL,
            level VARCHAR NOT NULL,
            joining_date DATE NOT NULL,
            is_active BOOLEAN NOT NULL,
            PRIMARY KEY (id),
            UNIQUE (code),
            UNIQUE (email)
        )
    """)
    op.execute("""
        CREATE TABLE exchange_rates (
            currency VARCHAR(3) NOT NULL,
            snapshot_date DATE NOT NULL,
            usd_per_unit NUMERIC(18, 8) NOT NULL,
            PRIMARY KEY (currency, snapshot_date),
            CONSTRAINT positive_rate CHECK (usd_per_unit > 0)
        )
    """)
    op.execute("""
        CREATE TABLE hr_users (
            id SERIAL NOT NULL,
            email VARCHAR NOT NULL,
            password_hash VARCHAR,
            PRIMARY KEY (id),
            UNIQUE (email)
        )
    """)
    op.execute("""
        CREATE TABLE salary_history (
            id SERIAL NOT NULL,
            employee_id INTEGER NOT NULL,
            amount NUMERIC(18, 2) NOT NULL,
            currency VARCHAR(3) NOT NULL,
            effective_date DATE NOT NULL,
            reason VARCHAR NOT NULL,
            changed_by INTEGER NOT NULL,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            PRIMARY KEY (id),
            CONSTRAINT one_salary_per_day UNIQUE (employee_id, effective_date),
            CONSTRAINT positive_salary CHECK (amount > 0),
            FOREIGN KEY(employee_id) REFERENCES employees (id),
            FOREIGN KEY(changed_by) REFERENCES hr_users (id)
        )
    """)


def downgrade():
    op.drop_table("salary_history")
    op.drop_table("hr_users")
    op.drop_table("exchange_rates")
    op.drop_table("employees")
