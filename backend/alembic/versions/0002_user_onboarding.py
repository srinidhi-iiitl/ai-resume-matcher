"""Add user onboarding state and career preferences

Revision ID: 0002_user_onboarding
Revises: 0001_initial_schema
Create Date: 2026-12-24
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "0002_user_onboarding"
down_revision: Union[str, None] = "0001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("onboarding_completed", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("onboarding_skipped", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "users",
        sa.Column("career_preferences", sa.JSON(), nullable=True),
    )

    # Mark pre-existing accounts as having completed onboarding so returning
    # users are taken straight to the dashboard instead of being re-onboarded.
    users_table = sa.table(
        "users",
        sa.column("onboarding_completed", sa.Boolean()),
    )
    op.execute(users_table.update().values(onboarding_completed=True))


def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("career_preferences")
        batch_op.drop_column("onboarding_skipped")
        batch_op.drop_column("onboarding_completed")
