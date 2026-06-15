from datetime import datetime

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Reservation, Screening
from app.models.enums import ACTIVE_RESERVATION_STATUSES, ACTIVE_SCREENING_STATUSES


class ScreeningRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, screening: Screening) -> Screening:
        self.db.add(screening)
        return screening

    def get(self, screening_id: int) -> Screening | None:
        stmt = (
            select(Screening)
            .options(selectinload(Screening.room), selectinload(Screening.anime), selectinload(Screening.reservations))
            .where(Screening.id == screening_id)
        )
        return self.db.scalar(stmt)

    def list(
        self,
        status: str | None,
        anime_id: int | None,
        room_id: int | None,
        limit: int,
        offset: int,
    ) -> tuple[list[Screening], int]:
        stmt: Select[tuple[Screening]] = select(Screening).order_by(Screening.starts_at, Screening.id)
        count_stmt = select(func.count(Screening.id))
        if status:
            stmt = stmt.where(Screening.status == status)
            count_stmt = count_stmt.where(Screening.status == status)
        if anime_id:
            stmt = stmt.where(Screening.anime_id == anime_id)
            count_stmt = count_stmt.where(Screening.anime_id == anime_id)
        if room_id:
            stmt = stmt.where(Screening.room_id == room_id)
            count_stmt = count_stmt.where(Screening.room_id == room_id)
        total = int(self.db.scalar(count_stmt) or 0)
        rows = list(self.db.scalars(stmt.limit(limit).offset(offset)).all())
        return rows, total

    def find_room_overlap(
        self,
        room_id: int,
        starts_at: datetime,
        ends_at: datetime,
        ignore_screening_id: int | None = None,
    ) -> Screening | None:
        # Regra de intervalo: A comeca antes de B terminar e A termina depois de B comecar.
        # Eu demorei para fixar essa condicao porque igualdade simples de data nao pega
        # sobreposicao parcial de horarios.
        stmt = select(Screening).where(
            Screening.room_id == room_id,
            Screening.status.in_(ACTIVE_SCREENING_STATUSES),
            Screening.starts_at < ends_at,
            Screening.ends_at > starts_at,
        )
        if ignore_screening_id is not None:
            stmt = stmt.where(Screening.id != ignore_screening_id)
        return self.db.scalar(stmt)

    def has_active_screening_for_room(self, room_id: int) -> bool:
        stmt = select(Screening.id).where(Screening.room_id == room_id, Screening.status.in_(ACTIVE_SCREENING_STATUSES))
        return self.db.scalar(stmt) is not None


class ReservationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, reservation: Reservation) -> Reservation:
        self.db.add(reservation)
        return reservation

    def get(self, reservation_id: int) -> Reservation | None:
        return self.db.get(Reservation, reservation_id)

    def find_active_by_fan(self, screening_id: int, fan_id: int) -> Reservation | None:
        stmt = select(Reservation).where(
            Reservation.screening_id == screening_id,
            Reservation.fan_id == fan_id,
            Reservation.status.in_(ACTIVE_RESERVATION_STATUSES),
        )
        return self.db.scalar(stmt)

    def next_waitlist_position(self, screening_id: int) -> int:
        stmt = select(func.max(Reservation.waitlist_position)).where(Reservation.screening_id == screening_id)
        return int(self.db.scalar(stmt) or 0) + 1

    def list(self, screening_id: int | None, status: str | None) -> list[Reservation]:
        stmt = select(Reservation).order_by(Reservation.screening_id, Reservation.id)
        if screening_id:
            stmt = stmt.where(Reservation.screening_id == screening_id)
        if status:
            stmt = stmt.where(Reservation.status == status)
        return list(self.db.scalars(stmt).all())
