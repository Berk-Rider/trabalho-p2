from pydantic import BaseModel, Field, field_validator

from app.schemas.common import ORMModel


class AnimeCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    studio: str = Field(min_length=2, max_length=80)
    age_rating: int = Field(ge=0, le=18)
    duration_minutes: int = Field(gt=0, le=240)
    active: bool = True

    @field_validator("title", "studio")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return value.strip()


class AnimeOut(ORMModel):
    id: int
    title: str
    studio: str
    age_rating: int
    duration_minutes: int
    active: bool

