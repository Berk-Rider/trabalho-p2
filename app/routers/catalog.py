from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.security import require_basic_auth
from app.schemas.anime import AnimeCreate, AnimeOut
from app.schemas.common import MessageOut
from app.schemas.room import RoomCreate, RoomOut
from app.services.catalog_service import CatalogService

router = APIRouter(prefix="/catalog", tags=["catalog"], dependencies=[Depends(require_basic_auth)])


@router.post("/animes", response_model=AnimeOut, status_code=status.HTTP_201_CREATED)
def create_anime(payload: AnimeCreate, db: Session = Depends(get_db)) -> AnimeOut:
    return CatalogService(db).create_anime(payload)


@router.get("/animes", response_model=list[AnimeOut])
def list_animes(db: Session = Depends(get_db)) -> list[AnimeOut]:
    return CatalogService(db).list_animes()


@router.post("/rooms", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
def create_room(payload: RoomCreate, db: Session = Depends(get_db)) -> RoomOut:
    return CatalogService(db).create_room(payload)


@router.get("/rooms", response_model=list[RoomOut])
def list_rooms(db: Session = Depends(get_db)) -> list[RoomOut]:
    return CatalogService(db).list_rooms()


@router.delete("/rooms/{room_id}", response_model=MessageOut)
def delete_room(room_id: int, db: Session = Depends(get_db)) -> MessageOut:
    CatalogService(db).delete_room(room_id)
    return MessageOut(message="Sala removida.")

