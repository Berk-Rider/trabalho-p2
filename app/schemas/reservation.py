from pydantic import BaseModel, Field, model_validator

from app.schemas.common import ORMModel


class ReservationCreate(BaseModel):
    screening_id: int = Field(gt=0)
    fan_id: int = Field(gt=0)
    seats: int = Field(default=1, ge=1, le=6)
    accept_waitlist: bool = True

    @model_validator(mode="after")
    def group_size_needs_waitlist_choice(self) -> "ReservationCreate":
        if self.seats > 1 and self.accept_waitlist:
            raise ValueError("reservas em grupo nao entram em fila; envie accept_waitlist=false")
        return self


class ReservationOut(ORMModel):
    id: int
    screening_id: int
    fan_id: int
    status: str
    seats: int
    waitlist_position: int | None

