"""Safety checks for the one-time Supabase data migration command."""

from unittest.mock import MagicMock

import pytest
from scripts.migrate_to_supabase import (
    MigrationError,
    _assert_distinct_databases,
    _project_url,
    _validate_target_url,
    _verify_target_connection,
)
from sqlalchemy.engine import make_url


def test_target_accepts_expected_project_with_required_ssl() -> None:
    direct = make_url(
        "postgresql+psycopg://postgres:secret@"
        "db.scwaolrnqowcuzjnebdt.supabase.co:5432/postgres?sslmode=require"
    )
    pooler = make_url(
        "postgresql+psycopg://postgres.scwaolrnqowcuzjnebdt:secret@"
        "aws-0-region.pooler.supabase.com:5432/postgres?sslmode=require"
    )

    _validate_target_url(direct)
    _validate_target_url(pooler)
    assert _project_url(direct)
    assert _project_url(pooler)


@pytest.mark.parametrize(
    "url",
    [
        "postgresql+psycopg://u:p@localhost:5432/db",
        "postgresql+psycopg://postgres:secret@db.otherproject.supabase.co:5432/postgres"
        "?sslmode=require",
        "postgresql+psycopg://postgres:secret@"
        "db.scwaolrnqowcuzjnebdt.supabase.co:5432/postgres?sslmode=disable",
    ],
)
def test_target_rejects_wrong_project_or_missing_ssl(url: str) -> None:
    with pytest.raises(MigrationError):
        _validate_target_url(make_url(url))


def test_same_supabase_project_cannot_be_used_as_source() -> None:
    source = make_url(
        "postgresql+psycopg://postgres:secret@"
        "db.scwaolrnqowcuzjnebdt.supabase.co:5432/postgres?sslmode=require"
    )
    target = make_url(
        "postgresql+psycopg://postgres.scwaolrnqowcuzjnebdt:secret@"
        "aws-0-region.pooler.supabase.com:5432/postgres?sslmode=require"
    )

    with pytest.raises(MigrationError):
        _assert_distinct_databases(source, target)


@pytest.mark.parametrize(("client_tls", "should_fail"), [(True, False), (False, True)])
def test_target_connection_verifies_client_tls(
    client_tls: bool,
    should_fail: bool,
) -> None:
    engine = MagicMock()
    connection = engine.connect.return_value.__enter__.return_value
    connection.connection.driver_connection.pgconn.ssl_in_use = client_tls

    if should_fail:
        with pytest.raises(MigrationError, match="did not negotiate TLS"):
            _verify_target_connection(engine)
    else:
        _verify_target_connection(engine)

    connection.scalar.assert_not_called()
