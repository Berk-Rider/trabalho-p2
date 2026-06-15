"""add waitlist positions after capacity rule refinement

Revision ID: 0002_waitlist
Revises: 0001_initial
Create Date: 2026-06-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_waitlist"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("reservations", sa.Column("waitlist_position", sa.Integer(), nullable=True))
    op.create_unique_constraint(
        "uq_reservation_waitlist_position",
        "reservations",
        ["screening_id", "waitlist_position"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_reservation_waitlist_position", "reservations", type_="unique")
    op.drop_column("reservations", "waitlist_position")

