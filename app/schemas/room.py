from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel


class RoomCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    capacity: int = Field(ge=1, le=500)
    active: bool = True

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        return value.strip()


class RoomOut(ORMModel):
    id: int
    name: str
    capacity: int
    active: bool

