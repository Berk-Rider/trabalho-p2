from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ReservationStatus


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        UniqueConstraint("screening_id", "fan_id", name="uq_reservation_screening_fan"),
        UniqueConstraint("screening_id", "waitlist_position", name="uq_reservation_waitlist_position"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    screening_id: Mapped[int] = mapped_column(ForeignKey("screenings.id"), nullable=False, index=True)
    fan_id: Mapped[int] = mapped_column(ForeignKey("fans.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default=ReservationStatus.CONFIRMED.value, nullable=False, index=True)
    seats: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    waitlist_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)

    screening: Mapped["Screening"] = relationship(back_populates="reservations")
    fan: Mapped["Fan"] = relationship(back_populates="reservations")

