"""PostgreSQL connection and the session used by each request."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Parent class of every table model."""


def get_db() -> Iterator[Session]:
    """Give one request its own session and close it when the request ends."""
    with SessionLocal() as db:
        yield db
