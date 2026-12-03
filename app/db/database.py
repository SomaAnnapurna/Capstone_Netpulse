from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


DATABASE_URL = "sqlite:///./netpulse.db"
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


@contextmanager
def session_unit_of_work(
    factory: sessionmaker[Session],
) -> Generator[Session, None, None]:
    """Commit once on success; roll back failures and always close the session."""
    session = factory()
    try:
        yield session
        session.commit()
    except BaseException:
        session.rollback()
        raise
    finally:
        session.close()


def get_session() -> Generator[Session, None, None]:
    with session_unit_of_work(SessionLocal) as session:
        yield session


def create_schema(bind: Engine = engine) -> None:
    # Import registers ORM tables with Base.metadata before create_all.
    from app.db import models  # noqa: F401

    Base.metadata.create_all(bind=bind)
