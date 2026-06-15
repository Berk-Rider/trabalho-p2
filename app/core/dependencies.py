from collections.abc import Generator

from sqlalchemy.orm import Session

from app.core.database import get_db as database_session


def get_db() -> Generator[Session, None, None]:
    yield from database_session()

