from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Fan


class FanRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(self, fan: Fan) -> Fan:
        self.db.add(fan)
        return fan

    def get(self, fan_id: int) -> Fan | None:
        return self.db.get(Fan, fan_id)

    def list(self) -> list[Fan]:
        return list(self.db.scalars(select(Fan).order_by(Fan.nickname)).all())

