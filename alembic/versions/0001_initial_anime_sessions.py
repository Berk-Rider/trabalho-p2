"""initial anime sessions schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-15
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "animes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("studio", sa.String(length=80), nullable=False),
        sa.Column("age_rating", sa.Integer(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("title"),
    )
    op.create_index("ix_animes_title", "animes", ["title"])
    op.create_table(
        "fans",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nickname", sa.String(length=80), nullable=False),
        sa.Column("email", sa.String(length=160), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("affinity_points", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("nickname"),
        sa.UniqueConstraint("email"),
    )
    op.create_index("ix_fans_nickname", "fans", ["nickname"])
    op.create_table(
        "rooms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "screenings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("anime_id", sa.Integer(), sa.ForeignKey("animes.id"), nullable=False),
        sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id"), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="draft"),
        sa.Column("seats_reserved", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lock_version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.create_index("ix_screenings_anime_id", "screenings", ["anime_id"])
    op.create_index("ix_screenings_room_id", "screenings", ["room_id"])
    op.create_index("ix_screenings_starts_at", "screenings", ["starts_at"])
    op.create_index("ix_screenings_ends_at", "screenings", ["ends_at"])
    op.create_index("ix_screenings_status", "screenings", ["status"])
    op.create_table(
        "reservations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("screening_id", sa.Integer(), sa.ForeignKey("screenings.id"), nullable=False),
        sa.Column("fan_id", sa.Integer(), sa.ForeignKey("fans.id"), nullable=False),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="confirmed"),
        sa.Column("seats", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("screening_id", "fan_id", name="uq_reservation_screening_fan"),
    )
    op.create_index("ix_reservations_screening_id", "reservations", ["screening_id"])
    op.create_index("ix_reservations_fan_id", "reservations", ["fan_id"])
    op.create_index("ix_reservations_status", "reservations", ["status"])


def downgrade() -> None:
    op.drop_index("ix_reservations_status", table_name="reservations")
    op.drop_index("ix_reservations_fan_id", table_name="reservations")
    op.drop_index("ix_reservations_screening_id", table_name="reservations")
    op.drop_table("reservations")
    op.drop_index("ix_screenings_status", table_name="screenings")
    op.drop_index("ix_screenings_ends_at", table_name="screenings")
    op.drop_index("ix_screenings_starts_at", table_name="screenings")
    op.drop_index("ix_screenings_room_id", table_name="screenings")
    op.drop_index("ix_screenings_anime_id", table_name="screenings")
    op.drop_table("screenings")
    op.drop_table("rooms")
    op.drop_index("ix_fans_nickname", table_name="fans")
    op.drop_table("fans")
    op.drop_index("ix_animes_title", table_name="animes")
    op.drop_table("animes")

