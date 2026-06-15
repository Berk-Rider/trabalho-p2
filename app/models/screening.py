from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import ScreeningStatus


class Screening(Base):
    __tablename__ = "screenings"

    id: Mapped[int] = mapped_column(primary_key=True)
    anime_id: Mapped[int] = mapped_column(ForeignKey("animes.id"), nullable=False, index=True)
    room_id: Mapped[int] = mapped_column(ForeignKey("rooms.id"), nullable=False, index=True)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), default=ScreeningStatus.DRAFT.value, nullable=False, index=True)
    seats_reserved: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lock_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    anime: Mapped["Anime"] = relationship(back_populates="screenings")
    room: Mapped["Room"] = relationship(back_populates="screenings")
    reservations: Mapped[list["Reservation"]] = relationship(back_populates="screening")
    audits: Mapped[list["ScreeningAudit"]] = relationship(back_populates="screening")

