from fastapi import status
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessError
from app.models import Anime, Room
from app.repositories.catalog_repository import AnimeRepository, RoomRepository
from app.repositories.screening_repository import ScreeningRepository
from app.schemas.anime import AnimeCreate
from app.schemas.room import RoomCreate


class CatalogService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.animes = AnimeRepository(db)
        self.rooms = RoomRepository(db)
        self.screenings = ScreeningRepository(db)

    def create_anime(self, payload: AnimeCreate) -> Anime:
        anime = Anime(**payload.model_dump())
        self.animes.create(anime)
        self.db.commit()
        self.db.refresh(anime)
        return anime

    def list_animes(self) -> list[Anime]:
        return self.animes.list()

    def create_room(self, payload: RoomCreate) -> Room:
        room = Room(**payload.model_dump())
        self.rooms.create(room)
        self.db.commit()
        self.db.refresh(room)
        return room

    def list_rooms(self) -> list[Room]:
        return self.rooms.list()

    def delete_room(self, room_id: int) -> None:
        room = self.rooms.get(room_id)
        if room is None:
            raise BusinessError("ROOM_NOT_FOUND", "Sala nao encontrada.", status.HTTP_404_NOT_FOUND)
        if self.screenings.has_active_screening_for_room(room_id):
            raise BusinessError(
                "ROOM_HAS_ACTIVE_SCREENINGS",
                "Sala com sessoes ativas nao pode ser removida; cancele ou finalize as sessoes antes.",
                status.HTTP_409_CONFLICT,
                {"room_id": room_id},
            )
        self.db.delete(room)
        self.db.commit()

