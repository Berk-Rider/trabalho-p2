from pydantic import BaseModel, ConfigDict, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class TransitionIn(BaseModel):
    reason: str = Field(min_length=5, max_length=240)


class MessageOut(BaseModel):
    message: str

