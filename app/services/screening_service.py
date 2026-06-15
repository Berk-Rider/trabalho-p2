from datetime import timedelta

from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models import Reservation, Screening, ScreeningAudit
from app.models.enums import (
    ALLOWED_SCREENING_TRANSITIONS,
    ReservationStatus,
    ScreeningStatus,
    TERMINAL_SCREENING_STATUSES,
)
from app.repositories.catalog_repository import AnimeRepository, RoomRepository
from app.repositories.fan_repository import FanRepository
from app.repositories.screening_repository import ReservationRepository, ScreeningRepository
from app.schemas.reservation import ReservationCreate
from app.schemas.screening import ScreeningCreate, ScreeningSummaryOut


class ScreeningService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.animes = AnimeRepository(db)
        self.rooms = RoomRepository(db)
        self.fans = FanRepository(db)
        self.screenings = ScreeningRepository(db)
        self.reservations = ReservationRepository(db)

    def create_screening(self, payload: ScreeningCreate) -> Screening:
        anime = self.animes.get(payload.anime_id)
        if anime is None:
            raise BusinessError("ANIME_NOT_FOUND", "Anime nao encontrado.", status.HTTP_404_NOT_FOUND)
        room = self.rooms.get(payload.room_id)
        if room is None:
            raise BusinessError("ROOM_NOT_FOUND", "Sala nao encontrada.", status.HTTP_404_NOT_FOUND)
        if not anime.active:
            raise BusinessError("ANIME_INACTIVE", "Anime inativo nao pode receber nova sessao.", status.HTTP_409_CONFLICT)
        if not room.active:
            raise BusinessError("ROOM_INACTIVE", "Sala inativa nao pode receber sessao.", status.HTTP_409_CONFLICT)

        # Ponto para explicar na apresentacao: o fim da sessao nao vem do cliente.
        # Ele e calculado pela duracao oficial do anime mais o tempo de limpeza/troca da sala.
        ends_at = payload.starts_at + timedelta(minutes=anime.duration_minutes + payload.buffer_minutes)
        conflict = self.screenings.find_room_overlap(room.id, payload.starts_at, ends_at)
        if conflict is not None:
            raise BusinessError(
                "SCREENING_TIME_CONFLICT",
                "Ja existe uma sessao ativa nesta sala no periodo solicitado.",
                status.HTTP_409_CONFLICT,
                {"conflicting_screening_id": conflict.id, "room_id": room.id},
            )
        screening = Screening(anime_id=anime.id, room_id=room.id, starts_at=payload.starts_at, ends_at=ends_at)
        self.screenings.create(screening)
        self.db.flush()
        self._audit(screening, None, ScreeningStatus.DRAFT.value, "sessao criada em rascunho")
        self.db.commit()
        return self._require_screening(screening.id)

    def list_screenings(
        self,
        status_filter: str | None,
        anime_id: int | None,
        room_id: int | None,
        limit: int,
        offset: int,
    ) -> dict[str, object]:
        rows, total = self.screenings.list(status_filter, anime_id, room_id, limit, offset)
        return {"items": [self._summary(row) for row in rows], "total": total, "limit": limit, "offset": offset}

    def transition(self, screening_id: int, new_status: ScreeningStatus, reason: str) -> Screening:
        screening = self._require_screening(screening_id)
        self._ensure_transition(screening, new_status.value)
        if new_status == ScreeningStatus.SCHEDULED:
            # Esta rechecagem parece repetida, mas evita aprovar um rascunho antigo
            # se outra sessao ocupou a sala depois da criacao inicial.
            self._ensure_room_still_free(screening)
        if new_status == ScreeningStatus.CANCELLED:
            self._cancel_active_reservations(screening)
        old_status = screening.status
        screening.status = new_status.value
        screening.lock_version += 1
        self._audit(screening, old_status, new_status.value, reason)
        self.db.commit()
        return self._require_screening(screening.id)

    def create_reservation(self, payload: ReservationCreate) -> Reservation:
        screening = self._require_screening(payload.screening_id)
        fan = self.fans.get(payload.fan_id)
        if fan is None:
            raise BusinessError("FAN_NOT_FOUND", "Fa nao encontrado.", status.HTTP_404_NOT_FOUND)
        if not fan.active:
            raise BusinessError("FAN_INACTIVE", "Fa inativo nao pode reservar lugar.", status.HTTP_409_CONFLICT)
        if fan.age < screening.anime.age_rating:
            raise BusinessError(
                "AGE_RATING_BLOCKED",
                "Fa nao atende a classificacao indicativa do anime.",
                status.HTTP_409_CONFLICT,
                {"fan_age": fan.age, "age_rating": screening.anime.age_rating},
            )
        if screening.status not in {ScreeningStatus.SCHEDULED.value, ScreeningStatus.CHECK_IN_OPEN.value}:
            raise BusinessError(
                "SCREENING_NOT_BOOKABLE",
                "Reservas so podem ser feitas em sessoes agendadas ou com check-in aberto.",
                status.HTTP_409_CONFLICT,
                {"current_status": screening.status},
            )
        duplicate = self.reservations.find_active_by_fan(screening.id, fan.id)
        if duplicate is not None:
            raise BusinessError(
                "DUPLICATE_RESERVATION",
                "Este fa ja possui reserva ativa para a sessao.",
                status.HTTP_409_CONFLICT,
                {"reservation_id": duplicate.id},
            )

        # Foi a parte mais trabalhosa de entender: a capacidade nao e um campo solto
        # da reserva; ela depende da sala da sessao e das reservas ja confirmadas.
        available = screening.room.capacity - screening.seats_reserved
        if payload.seats <= available:
            reservation = Reservation(screening_id=screening.id, fan_id=fan.id, seats=payload.seats)
            screening.seats_reserved += payload.seats
        elif payload.accept_waitlist and payload.seats == 1:
            # A fila e propositalmente individual. Grupo em fila cria um problema
            # de justica: uma pessoa sozinha poderia caber antes de um grupo grande.
            reservation = Reservation(
                screening_id=screening.id,
                fan_id=fan.id,
                seats=1,
                status=ReservationStatus.WAITLISTED.value,
                waitlist_position=self.reservations.next_waitlist_position(screening.id),
            )
        else:
            raise BusinessError(
                "SCREENING_FULL",
                "Nao ha lugares suficientes para esta reserva.",
                status.HTTP_409_CONFLICT,
                {"requested_seats": payload.seats, "available_seats": available},
            )

        self.reservations.create(reservation)
        self.db.commit()
        self.db.refresh(reservation)
        return reservation

    def list_reservations(self, screening_id: int | None, status_filter: str | None) -> list[Reservation]:
        return self.reservations.list(screening_id, status_filter)

    def summary(self, screening_id: int) -> ScreeningSummaryOut:
        return self._summary(self._require_screening(screening_id))

    def _require_screening(self, screening_id: int) -> Screening:
        screening = self.screenings.get(screening_id)
        if screening is None:
            raise BusinessError("SCREENING_NOT_FOUND", "Sessao nao encontrada.", status.HTTP_404_NOT_FOUND)
        return screening

    def _ensure_transition(self, screening: Screening, new_status: str) -> None:
        allowed = ALLOWED_SCREENING_TRANSITIONS[screening.status]
        if new_status not in allowed:
            # Estados terminais nao voltam porque a auditoria e as reservas ja foram
            # consolidadas. Foi uma decisao de dominio, nao so uma validacao tecnica.
            raise BusinessError(
                "INVALID_SCREENING_TRANSITION",
                "Transicao de estado nao permitida para esta sessao.",
                status.HTTP_409_CONFLICT,
                {
                    "current_status": screening.status,
                    "requested_status": new_status,
                    "terminal": screening.status in TERMINAL_SCREENING_STATUSES,
                },
            )

    def _ensure_room_still_free(self, screening: Screening) -> None:
        conflict = self.screenings.find_room_overlap(
            screening.room_id,
            screening.starts_at,
            screening.ends_at,
            ignore_screening_id=screening.id,
        )
        if conflict is not None:
            raise BusinessError(
                "SCREENING_TIME_CONFLICT",
                "A sala deixou de estar livre no periodo da sessao.",
                status.HTTP_409_CONFLICT,
                {"conflicting_screening_id": conflict.id},
            )

    def _cancel_active_reservations(self, screening: Screening) -> None:
        # Cancelar a sessao tambem cancela reservas e fila. Sem isso, sobrariam
        # filhos ativos apontando para um evento que o dominio considera encerrado.
        for reservation in screening.reservations:
            if reservation.status in {ReservationStatus.CONFIRMED.value, ReservationStatus.WAITLISTED.value}:
                reservation.status = ReservationStatus.CANCELLED.value
        screening.seats_reserved = 0

    def _audit(self, screening: Screening, old_status: str | None, new_status: str, reason: str) -> None:
        self.db.add(ScreeningAudit(screening_id=screening.id, old_status=old_status, new_status=new_status, reason=reason))

    def _summary(self, screening: Screening) -> ScreeningSummaryOut:
        # Campo derivado usado em relatorio: nao fica salvo no banco para evitar
        # divergencia quando a capacidade da sala ou as reservas mudarem.
        capacity = screening.room.capacity
        available = max(0, capacity - screening.seats_reserved)
        occupancy = 0.0 if capacity == 0 else round(screening.seats_reserved / capacity, 4)
        return ScreeningSummaryOut(
            id=screening.id,
            anime_id=screening.anime_id,
            room_id=screening.room_id,
            starts_at=screening.starts_at,
            ends_at=screening.ends_at,
            status=screening.status,
            seats_reserved=screening.seats_reserved,
            lock_version=screening.lock_version,
            occupancy_rate=occupancy,
            seats_available=available,
        )
