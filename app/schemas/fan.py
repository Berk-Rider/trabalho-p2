from pydantic import BaseModel, EmailStr, Field, field_validator

from app.schemas.common import ORMModel


class FanCreate(BaseModel):
    nickname: str = Field(min_length=2, max_length=80)
    email: EmailStr
    age: int = Field(ge=10, le=120)
    affinity_points: int = Field(default=0, ge=0)
    active: bool = True

    @field_validator("nickname")
    @classmethod
    def nickname_without_spaces(cls, value: str) -> str:
        value = value.strip()
        if " " in value:
            raise ValueError("nickname nao deve conter espacos")
        return value


class FanOut(ORMModel):
    id: int
    nickname: str
    email: str
    age: int
    affinity_points: int
    active: bool

