"""Safely migrate the inspected BWP PostgreSQL database to its Supabase project."""

from __future__ import annotations

import base64
import hashlib
import json
import sys
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from enum import Enum
from pathlib import Path
from uuid import UUID

from alembic import command
from alembic.config import Config
from sqlalchemy import (
    CheckConstraint,
    MetaData,
    Table,
    UniqueConstraint,
    create_engine,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.engine import URL, Connection, Engine, make_url

import app.models  # noqa: F401
from app.core.config import get_settings
from app.core.database import Base, SessionLocal
from app.services.kyc_storage import KYCObjectStorage, KYCStorageError

PROJECT_REF = "scwaolrnqowcuzjnebdt"
HEAD_REVISION = "b6c4a9d21f70"
KNOWN_REVISIONS = {
    "900c98342389",
    "4e2d9a1c7f31",
    "71bc6f4a8d20",
    "8d30c41a5f2b",
    HEAD_REVISION,
}
BATCH_SIZE = 500


class MigrationError(RuntimeError):
    """Raised when a precondition or migration verification fails."""


def _postgres_url(value: str) -> URL:
    try:
        url = make_url(value.strip())
    except Exception as exc:
        raise MigrationError("A database URL could not be parsed.") from exc
    if url.drivername in ("postgres", "postgresql"):
        url = url.set(drivername="postgresql+psycopg")
    if url.drivername != "postgresql+psycopg" or not url.host or not url.database:
        raise MigrationError("Both database URLs must identify PostgreSQL databases.")
    return url


def _project_url(url: URL) -> bool:
    host = (url.host or "").lower()
    username = (url.username or "").lower()
    return (host.endswith(".supabase.co") or host.endswith(".supabase.com")) and (
        PROJECT_REF in host or PROJECT_REF in username
    )


def _validate_target_url(url: URL) -> None:
    if not _project_url(url):
        raise MigrationError("DATABASE_URL does not identify the expected Supabase project.")
    sslmode = url.query.get("sslmode")
    if isinstance(sslmode, (list, tuple)):
        sslmode = sslmode[0] if sslmode else None
    if str(sslmode).lower() not in {"require", "verify-ca", "verify-full"}:
        raise MigrationError("Supabase DATABASE_URL must require TLS with sslmode=require.")


def _assert_distinct_databases(source: URL, target: URL) -> None:
    source_identity = (source.host, source.port or 5432, source.database, source.username)
    target_identity = (target.host, target.port or 5432, target.database, target.username)
    if source_identity == target_identity or _project_url(source):
        raise MigrationError(
            "Source and target must be distinct; the source cannot be this project."
        )


def _public_tables(connection: Connection) -> set[str]:
    return set(inspect(connection).get_table_names(schema="public"))


def _revision_values(connection: Connection) -> list[str]:
    if "alembic_version" not in _public_tables(connection):
        return []
    return list(
        connection.execute(text("SELECT version_num FROM public.alembic_version")).scalars().all()
    )


def _row_count(connection: Connection, table: Table) -> int:
    return int(connection.scalar(select(func.count()).select_from(table)) or 0)


def _normalize_value(value: object) -> object:
    if isinstance(value, Enum):
        return _normalize_value(value.value)
    if isinstance(value, (datetime, date, time)):
        return {"datetime": value.isoformat()}
    if isinstance(value, timedelta):
        return {"timedelta": str(value)}
    if isinstance(value, Decimal):
        return {"decimal": str(value)}
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, (bytes, bytearray, memoryview)):
        return {"bytes": base64.b64encode(bytes(value)).decode("ascii")}
    if isinstance(value, dict):
        return {str(key): _normalize_value(item) for key, item in sorted(value.items())}
    if isinstance(value, (list, tuple)):
        return [_normalize_value(item) for item in value]
    if isinstance(value, float) and not value.is_integer():
        return {"float": value.hex()}
    return value


def _table_digest(
    connection: Connection,
    table: Table,
    column_names: list[str],
) -> tuple[int, str]:
    primary_key = [table.c[column.name] for column in table.primary_key.columns]
    if not primary_key or any(column.name not in column_names for column in primary_key):
        raise MigrationError(f"Table {table.name} has no compatible primary key for validation.")

    statement = select(*(table.c[name] for name in column_names)).order_by(*primary_key)
    digest = hashlib.sha256()
    count = 0
    for row in connection.execute(statement).mappings().yield_per(BATCH_SIZE):
        payload = json.dumps(
            [_normalize_value(row[name]) for name in column_names],
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
        )
        digest.update(payload.encode("utf-8"))
        digest.update(b"\n")
        count += 1
    return count, digest.hexdigest()


def _expected_table_names() -> set[str]:
    return set(Base.metadata.tables)


def _existing_target_state(
    engine: Engine,
    expected_names: set[str],
) -> tuple[set[str], list[str]]:
    with engine.connect() as connection:
        tables = _public_tables(connection)
        app_tables = tables.intersection(expected_names)
        revisions = _revision_values(connection)
        if app_tables and app_tables != expected_names:
            raise MigrationError(
                "Target has a partial application schema; refusing to alter it automatically."
            )
        if app_tables:
            if revisions != [HEAD_REVISION]:
                raise MigrationError(
                    "Target application schema exists but is not at the expected Alembic head."
                )
        elif revisions:
            raise MigrationError(
                "Target has an Alembic revision but no complete application schema."
            )
        return app_tables, revisions


def _verify_target_connection(engine: Engine) -> None:
    with engine.connect() as connection:
        ssl_active = connection.scalar(
            text("SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()")
        )
    if ssl_active is not True:
        raise MigrationError("The Supabase database connection did not negotiate TLS.")


def _upgrade_schema(engine: Engine, expected_names: set[str]) -> None:
    app_tables, _ = _existing_target_state(engine, expected_names)
    if app_tables:
        print("Target schema is already at the current Alembic head.")
        return

    root = Path(__file__).resolve().parents[1]
    config = Config(str(root / "alembic.ini"))
    config.set_main_option("script_location", str(root / "alembic"))
    command.upgrade(config, "head")

    with engine.connect() as connection:
        tables = _public_tables(connection)
        missing = expected_names - tables
        current_revisions = _revision_values(connection)
    if missing or current_revisions != [HEAD_REVISION]:
        missing_list = ", ".join(sorted(missing))
        raise MigrationError(
            "Alembic upgrade did not produce the expected schema"
            + (f"; missing tables: {missing_list}" if missing_list else "")
        )
    print(f"Alembic schema upgrade verified at {HEAD_REVISION}.")


def _verify_schema(connection: Connection) -> None:
    inspector = inspect(connection)
    tables = _public_tables(connection)
    missing = _expected_table_names() - tables
    if missing:
        raise MigrationError(
            f"Expected application tables are missing: {', '.join(sorted(missing))}."
        )

    for table in Base.metadata.sorted_tables:
        actual_columns = {
            column["name"] for column in inspector.get_columns(table.name, schema="public")
        }
        expected_columns = {column.name for column in table.columns}
        if not expected_columns.issubset(actual_columns):
            raise MigrationError(f"Column verification failed for {table.name}.")

        actual_pk = tuple(
            inspector.get_pk_constraint(table.name, schema="public").get("constrained_columns")
            or ()
        )
        expected_pk = tuple(column.name for column in table.primary_key.columns)
        if actual_pk != expected_pk:
            raise MigrationError(f"Primary key verification failed for {table.name}.")

        expected_fks = {
            (
                tuple(element.parent.name for element in constraint.elements),
                constraint.elements[0].column.table.name,
                tuple(element.column.name for element in constraint.elements),
            )
            for constraint in table.foreign_key_constraints
        }
        actual_fks = {
            (
                tuple(item.get("constrained_columns") or ()),
                item.get("referred_table"),
                tuple(item.get("referred_columns") or ()),
            )
            for item in inspector.get_foreign_keys(table.name, schema="public")
        }
        if not expected_fks.issubset(actual_fks):
            raise MigrationError(f"Foreign-key verification failed for {table.name}.")

        expected_indexes = {
            (tuple(index.columns.keys()), bool(index.unique)) for index in table.indexes
        }
        actual_indexes = {
            (tuple(item.get("column_names") or ()), bool(item.get("unique")))
            for item in inspector.get_indexes(table.name, schema="public")
        }
        if not expected_indexes.issubset(actual_indexes):
            raise MigrationError(f"Index verification failed for {table.name}.")

        expected_unique = {
            tuple(constraint.columns.keys())
            for constraint in table.constraints
            if isinstance(constraint, UniqueConstraint)
        }
        actual_unique = {
            tuple(item.get("column_names") or ())
            for item in inspector.get_unique_constraints(table.name, schema="public")
        }
        if not expected_unique.issubset(actual_unique):
            raise MigrationError(f"Unique-constraint verification failed for {table.name}.")

        expected_checks = sum(
            isinstance(constraint, CheckConstraint) for constraint in table.constraints
        )
        actual_checks = len(inspector.get_check_constraints(table.name, schema="public"))
        if actual_checks < expected_checks:
            raise MigrationError(f"Check-constraint verification failed for {table.name}.")


def _reflect_tables(connection: Connection, names: set[str]) -> dict[str, Table]:
    metadata = MetaData()
    return {
        table.name: Table(
            table.name,
            metadata,
            schema="public",
            autoload_with=connection,
            resolve_fks=False,
        )
        for table in Base.metadata.sorted_tables
        if table.name in names
    }


def _source_snapshot(connection: Connection) -> tuple[dict[str, Table], dict[str, int]]:
    connection.exec_driver_sql("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    tables = _public_tables(connection)
    expected_names = _expected_table_names()
    unknown_tables = tables - expected_names - {"alembic_version"}
    if unknown_tables:
        raise MigrationError(
            "Source contains public tables outside the inspected BWP schema; "
            "review them before migration."
        )

    revisions = _revision_values(connection)
    if not revisions or not set(revisions).issubset(KNOWN_REVISIONS):
        raise MigrationError("Source Alembic revision is missing or not recognized.")

    source_names = tables.intersection(expected_names)
    source_tables = _reflect_tables(connection, source_names)
    counts = {name: _row_count(connection, source_tables[name]) for name in source_names}
    return source_tables, counts


def _verify_or_copy_data(
    source_connection: Connection,
    target_connection: Connection,
    source_tables: dict[str, Table],
    source_counts: dict[str, int],
) -> tuple[int, bool]:
    target_names = _expected_table_names()
    target_tables = _reflect_tables(target_connection, target_names)
    source_metadata = sum(source_counts.values())
    target_counts = {
        name: _row_count(target_connection, target_tables[name]) for name in target_names
    }
    target_has_rows = any(target_counts.values())

    common_columns: dict[str, list[str]] = {}
    source_digests: dict[str, str] = {}
    for name in target_names:
        source_table = source_tables.get(name)
        if source_table is None:
            if source_counts.get(name, 0) != 0:
                raise MigrationError(f"Source table {name} could not be reflected.")
            source_digests[name] = hashlib.sha256().hexdigest()
            common_columns[name] = []
            continue

        destination = target_tables[name]
        columns = [column.name for column in destination.columns if column.name in source_table.c]
        primary_key_names = {column.name for column in destination.primary_key.columns}
        if not primary_key_names.issubset(columns):
            raise MigrationError(f"Primary key columns differ for table {name}.")
        missing_required = [
            column.name
            for column in destination.columns
            if column.name not in columns
            and not column.nullable
            and column.server_default is None
            and column.default is None
            and not column.autoincrement
        ]
        if source_counts.get(name, 0) and missing_required:
            raise MigrationError(
                f"Target table {name} has required columns absent from the source."
            )
        common_columns[name] = columns
        count, digest = _table_digest(source_connection, source_table, columns)
        if count != source_counts.get(name, 0):
            raise MigrationError(f"Source row count changed while reading table {name}.")
        source_digests[name] = digest

    if target_has_rows:
        for name in target_names:
            destination = target_tables[name]
            columns = common_columns[name]
            if target_counts[name] != source_counts.get(name, 0):
                raise MigrationError(
                    "Target contains application data that does not match the source; "
                    "no rows were changed."
                )
            if columns:
                count, digest = _table_digest(target_connection, destination, columns)
                if count != target_counts[name] or digest != source_digests[name]:
                    raise MigrationError(
                        "Target contains application data that does not match the source; "
                        "no rows were changed."
                    )
        print("Target data already matches the source; duplicate copying skipped.")
        return source_metadata, False

    for table in Base.metadata.sorted_tables:
        source_table = source_tables.get(table.name)
        if source_table is None or not source_counts.get(table.name, 0):
            continue
        destination = target_tables[table.name]
        columns = common_columns[table.name]
        primary_key = [source_table.c[column.name] for column in source_table.primary_key.columns]
        statement = select(*(source_table.c[name] for name in columns)).order_by(*primary_key)
        result = source_connection.execute(statement).mappings().yield_per(BATCH_SIZE)
        batch: list[dict[str, object]] = []
        for row in result:
            batch.append({name: row[name] for name in columns})
            if len(batch) >= BATCH_SIZE:
                target_connection.execute(destination.insert(), batch)
                batch.clear()
        if batch:
            target_connection.execute(destination.insert(), batch)

    for name in target_names:
        destination = target_tables[name]
        actual_count = _row_count(target_connection, destination)
        if actual_count != source_counts.get(name, 0):
            raise MigrationError(f"Post-copy row count validation failed for table {name}.")
        columns = common_columns[name]
        if columns:
            actual_count, actual_digest = _table_digest(target_connection, destination, columns)
            if actual_count != source_counts.get(name, 0) or actual_digest != source_digests[name]:
                raise MigrationError(f"Post-copy content validation failed for table {name}.")
        if source_counts.get(name, 0):
            print(f"Verified {name}: {actual_count} rows.")
    return source_metadata, True


def _verify_fastapi_and_write_probe() -> None:
    from fastapi.testclient import TestClient
    from sqlalchemy import text

    from app.main import app

    with TestClient(app, base_url="https://migration-check.invalid") as client:
        response = client.get("/health")
    if response.status_code != 200 or response.json().get("database") != "connected":
        raise MigrationError("FastAPI /health did not verify the configured database.")

    session = SessionLocal()
    try:
        session.execute(
            text("CREATE TEMP TABLE bwp_migration_probe (value integer NOT NULL) ON COMMIT DROP")
        )
        session.execute(text("INSERT INTO bwp_migration_probe (value) VALUES (17)"))
        if session.scalar(text("SELECT value FROM bwp_migration_probe")) != 17:
            raise MigrationError("Database write/read probe returned an unexpected result.")
        session.rollback()
    finally:
        session.close()
    print("FastAPI /health and transactional database read/write probe passed.")


def main() -> int:
    settings = get_settings()
    if settings.SOURCE_DATABASE_URL is None:
        raise MigrationError("SOURCE_DATABASE_URL is not configured for the one-time migration.")

    source_url = _postgres_url(settings.SOURCE_DATABASE_URL.get_secret_value())
    target_url = _postgres_url(settings.DATABASE_URL)
    _validate_target_url(target_url)
    _assert_distinct_databases(source_url, target_url)

    source_engine = create_engine(
        source_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 8},
    )
    target_engine = create_engine(
        target_url,
        pool_pre_ping=True,
        connect_args={"connect_timeout": 8},
    )
    try:
        expected_names = _expected_table_names()
        with source_engine.connect() as source_connection:
            with source_connection.begin():
                source_tables, source_counts = _source_snapshot(source_connection)
                _verify_target_connection(target_engine)
                _upgrade_schema(target_engine, expected_names)
                with target_engine.connect() as target_connection:
                    _verify_schema(target_connection)
                    revisions = _revision_values(target_connection)
                    if revisions != [HEAD_REVISION]:
                        raise MigrationError("Target Alembic revision verification failed.")
                print(
                    f"Verified {len(expected_names)} application tables, indexes, "
                    "keys, and constraints."
                )
                with target_engine.begin() as target_connection:
                    total_rows, copied = _verify_or_copy_data(
                        source_connection,
                        target_connection,
                        source_tables,
                        source_counts,
                    )
        print(f"Source data validation completed for {total_rows} rows.")
        if copied:
            print("Source database was not modified; target inserts committed atomically.")

        _verify_fastapi_and_write_probe()
        try:
            storage = KYCObjectStorage.from_settings(settings)
        except KYCStorageError:
            print(
                "KYC storage configuration is incomplete; KYC upload verification remains pending."
            )
        else:
            storage.close()
            print("KYC encryption/storage configuration shape is valid (no document was uploaded).")
        return 0
    finally:
        source_engine.dispose()
        target_engine.dispose()


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except MigrationError as exc:
        print(f"Migration stopped safely: {exc}", file=sys.stderr)
        raise SystemExit(2) from None
    except Exception as exc:
        print(
            f"Migration failed without printing connection details ({type(exc).__name__}).",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
