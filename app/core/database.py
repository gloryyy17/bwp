"""SQLAlchemy 2.0 database engine, pooling, session factory, and connectivity helpers."""

from collections.abc import Generator
from typing import Any

from sqlalchemy import MetaData, create_engine, event, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

NAMING_CONVENTION: dict[str, str] = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


def build_engine_kwargs(database_url: str) -> dict[str, Any]:
    """Build engine options tailored to the configured database dialect."""
    kwargs: dict[str, Any] = {"pool_pre_ping": True}
    if not database_url.startswith("sqlite"):
        kwargs.update(
            {
                "pool_size": 10,
                "max_overflow": 20,
                "pool_recycle": 1800,
                "pool_timeout": 30,
                "connect_args": {"connect_timeout": 5},
            }
        )
    return kwargs


engine = create_engine(
    settings.DATABASE_URL,
    **build_engine_kwargs(settings.DATABASE_URL),
)

if settings.DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _configure_sqlite_connection(
        dbapi_connection: object,
        _connection_record: object,
    ) -> None:
        dbapi_connection.create_function("char_length", 1, len)  # type: ignore[attr-defined]
        dbapi_connection.create_function("btrim", 1, str.strip)  # type: ignore[attr-defined]
        cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Shared declarative base for all BWP SQLAlchemy ORM models."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a scoped Session with reliable cleanup."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_database_connectivity(db: Session | None = None) -> bool:
    """Execute a lightweight `SELECT 1` probe to verify database availability."""
    owns_session = db is None
    session = db if db is not None else SessionLocal()
    try:
        session.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
    finally:
        if owns_session:
            session.close()
