from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

POOL_SIZE = 15


@lru_cache
def get_engine() -> Engine:
    # Connections stay open: Postgres starts a process for each new one, which is slow in a rush.
    return create_engine(get_settings().database_url, pool_pre_ping=True, pool_size=POOL_SIZE, max_overflow=0)


@lru_cache
def _sessions() -> sessionmaker[Session]:
    return sessionmaker(get_engine(), expire_on_commit=False)


@contextmanager
def session_scope() -> Iterator[Session]:
    """One unit of work: commit on success, roll back on any error."""
    with _sessions().begin() as session:
        yield session
