from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel


class ScreeningCreate(BaseModel):
    anime_id: int = Field(gt=0)
    room_id: int = Field(gt=0)
    starts_at: datetime
    buffer_minutes: int = Field(default=15, ge=0, le=60)


class ScreeningOut(ORMModel):
    id: int
    anime_id: int
    room_id: int
    starts_at: datetime
    ends_at: datetime
    status: str
    seats_reserved: int
    lock_version: int


class ScreeningSummaryOut(ScreeningOut):
    occupancy_rate: float
    seats_available: int


class ScreeningWindowIn(BaseModel):
    starts_at: datetime
    ends_at: datetime

    @model_validator(mode="after")
    def ensure_order(self) -> "ScreeningWindowIn":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at deve ser posterior a starts_at")
        return self

