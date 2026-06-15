from sqlalchemy.orm import Session

from app.models import Fan
from app.repositories.fan_repository import FanRepository
from app.schemas.fan import FanCreate


class FanService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.fans = FanRepository(db)

    def create(self, payload: FanCreate) -> Fan:
        fan = Fan(**payload.model_dump())
        self.fans.create(fan)
        self.db.commit()
        self.db.refresh(fan)
        return fan

    def list(self) -> list[Fan]:
        return self.fans.list()

