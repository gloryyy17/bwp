"""Shared Pytest fixtures providing an isolated in-memory SQLAlchemy test database."""

import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["ENVIRONMENT"] = "testing"
os.environ["DATABASE_URL"] = (
    "postgresql+psycopg://bwp_user:super_secret_db_pass@localhost:5432/bwp_test_db"
)
os.environ["SECRET_KEY"] = "test-only-jwt-secret-key-at-least-32-chars"
os.environ["PAYMENT_WEBHOOK_SECRET"] = "test-only-webhook-secret-at-least-32-chars"
os.environ["ALLOWED_ORIGINS"] = "http://localhost:3000"
os.environ["MOCK_MODE"] = "true"

import app.models  # noqa: E402, F401
from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402


def _configure_sqlite_connection(dbapi_connection: object, _connection_record: object) -> None:
    dbapi_connection.create_function("char_length", 1, len)  # type: ignore[attr-defined]
    dbapi_connection.create_function("btrim", 1, str.strip)  # type: ignore[attr-defined]
    cursor = dbapi_connection.cursor()  # type: ignore[attr-defined]
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Yield a clean SQLite-backed SQLAlchemy session with full M0+ schema."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    event.listen(engine, "connect", _configure_sqlite_connection)
    Base.metadata.create_all(bind=engine)
    testing_session_local = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    session = testing_session_local()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def api_client(db_session: Session) -> Generator[TestClient, None, None]:
    """Yield a FastAPI TestClient wired to the isolated test db_session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
