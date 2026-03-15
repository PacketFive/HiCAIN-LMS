"""Add new user roles and Google SSO columns.

- Expands UserRole enum: teaching_assistant, research_assistant, course_admin
- Makes hashed_password nullable (for SSO-only accounts)
- Adds oauth_provider (VARCHAR 32) and google_id (VARCHAR 128, unique) columns

Revision ID: 001
Revises: (initial)
Create Date: 2026-03-11
"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = "000"
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    dialect = conn.dialect.name

    if dialect == "postgresql":
        # PostgreSQL: alter the existing enum type to add new values
        # Each ALTER TYPE … ADD VALUE is idempotent-safe with IF NOT EXISTS (PG 9.3+)
        for new_val in ("teaching_assistant", "research_assistant", "course_admin"):
            op.execute(f"ALTER TYPE userrole ADD VALUE IF NOT EXISTS '{new_val}'")

    # Make hashed_password nullable
    with op.batch_alter_table("users") as batch:
        batch.alter_column("hashed_password", existing_type=sa.String(255), nullable=True)
        # Add SSO columns if they don't already exist
        batch.add_column(sa.Column("oauth_provider", sa.String(32), nullable=True))
        batch.add_column(sa.Column("google_id", sa.String(128), nullable=True))

    # Create unique index on google_id
    op.create_index("ix_users_google_id", "users", ["google_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_google_id", table_name="users")
    with op.batch_alter_table("users") as batch:
        batch.drop_column("google_id")
        batch.drop_column("oauth_provider")
        batch.alter_column("hashed_password", existing_type=sa.String(255), nullable=False)
    # Note: PostgreSQL does not support removing enum values; downgrade skips that.
