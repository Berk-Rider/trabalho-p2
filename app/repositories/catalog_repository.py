from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Anime, Room


class AnimeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, anime: Anime) -> Anime:
        self.db.add(anime)
        return anime

    def get(self, anime_id: int) -> Anime | None:
        return self.db.get(Anime, anime_id)

    def list(self) -> list[Anime]:
        return list(self.db.scalars(select(Anime).order_by(Anime.title)).all())


class RoomRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, room: Room) -> Room:
        self.db.add(room)
        return room

    def get(self, room_id: int) -> Room | None:
        return self.db.get(Room, room_id)

    def list(self) -> list[Room]:
        return list(self.db.scalars(select(Room).order_by(Room.name)).all())

