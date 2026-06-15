from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db
from app.core.security import require_basic_auth
from app.schemas.fan import FanCreate, FanOut
from app.services.fan_service import FanService

router = APIRouter(prefix="/fans", tags=["fans"], dependencies=[Depends(require_basic_auth)])


@router.post("", response_model=FanOut, status_code=status.HTTP_201_CREATED)
def create_fan(payload: FanCreate, db: Session = Depends(get_db)) -> FanOut:
    return FanService(db).create(payload)


@router.get("", response_model=list[FanOut])
def list_fans(db: Session = Depends(get_db)) -> list[FanOut]:
    return FanService(db).list()

