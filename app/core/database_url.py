"""Safe SQLAlchemy URL construction for configured database URLs."""

from sqlalchemy.engine import URL, make_url


def build_database_url(value: str) -> URL:
    """Parse a database URL and rebuild it with its decoded password as raw input."""
    for prefix in ("postgres://", "postgresql://"):
        if value.startswith(prefix):
            value = f"postgresql+psycopg://{value[len(prefix) :]}"
            break

    parsed = make_url(value)
    return URL.create(
        drivername=parsed.drivername,
        username=parsed.username,
        password=parsed.password,
        host=parsed.host,
        port=parsed.port,
        database=parsed.database,
        query=parsed.query,
    )
