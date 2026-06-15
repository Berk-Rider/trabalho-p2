from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.security import require_basic_auth
from app.models.enums import ScreeningStatus
from app.schemas.common import TransitionIn
from app.schemas.reservation import ReservationCreate, ReservationOut
from app.schemas.screening import ScreeningCreate, ScreeningOut, ScreeningSummaryOut
from app.services.screening_service import ScreeningService

router = APIRouter(tags=["screenings"], dependencies=[Depends(require_basic_auth)])


@router.post("/screenings", response_model=ScreeningOut, status_code=status.HTTP_201_CREATED)
def create_screening(payload: ScreeningCreate, db: Session = Depends(get_db)) -> ScreeningOut:
    return ScreeningService(db).create_screening(payload)


@router.get("/screenings")
def list_screenings(
    status_filter: str | None = Query(default=None, alias="status"),
    anime_id: int | None = None,
    room_id: int | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return ScreeningService(db).list_screenings(status_filter, anime_id, room_id, limit, offset)


@router.get("/screenings/{screening_id}", response_model=ScreeningSummaryOut)
def get_screening(screening_id: int, db: Session = Depends(get_db)) -> ScreeningSummaryOut:
    return ScreeningService(db).summary(screening_id)


@router.post("/screenings/{screening_id}/schedule", response_model=ScreeningOut)
def schedule_screening(screening_id: int, payload: TransitionIn, db: Session = Depends(get_db)) -> ScreeningOut:
    return ScreeningService(db).transition(screening_id, ScreeningStatus.SCHEDULED, payload.reason)


@router.post("/screenings/{screening_id}/open-checkin", response_model=ScreeningOut)
def open_checkin(screening_id: int, payload: TransitionIn, db: Session = Depends(get_db)) -> ScreeningOut:
    return ScreeningService(db).transition(screening_id, ScreeningStatus.CHECK_IN_OPEN, payload.reason)


@router.post("/screenings/{screening_id}/finish", response_model=ScreeningOut)
def finish_screening(screening_id: int, payload: TransitionIn, db: Session = Depends(get_db)) -> ScreeningOut:
    return ScreeningService(db).transition(screening_id, ScreeningStatus.FINISHED, payload.reason)


@router.post("/screenings/{screening_id}/cancel", response_model=ScreeningOut)
def cancel_screening(screening_id: int, payload: TransitionIn, db: Session = Depends(get_db)) -> ScreeningOut:
    return ScreeningService(db).transition(screening_id, ScreeningStatus.CANCELLED, payload.reason)


@router.post("/reservations", response_model=ReservationOut, status_code=status.HTTP_201_CREATED)
def create_reservation(payload: ReservationCreate, db: Session = Depends(get_db)) -> ReservationOut:
    return ScreeningService(db).create_reservation(payload)


@router.get("/reservations", response_model=list[ReservationOut])
def list_reservations(
    screening_id: int | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> list[ReservationOut]:
    return ScreeningService(db).list_reservations(screening_id, status_filter)

