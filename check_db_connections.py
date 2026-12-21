import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.exc import SQLAlchemyError

from app.core.database_url import build_database_url

ENV_FILE = Path(__file__).resolve().parent / ".env.dev"


def check_database(name, variable, is_supabase=False):
    print(f"\n--- {name} ---")

    raw_url = os.getenv(variable)

    if not raw_url:
        print("Configuration: FAIL (variable missing)")
        return

    try:
        url = build_database_url(raw_url)
    except (SQLAlchemyError, TypeError, ValueError) as error:
        print("URL parsing: FAIL")
        print("Error category:", type(error).__name__)
        print("Diagnosis: Invalid or unsupported database URL configuration.")
        return

    print("URL parsing: PASS")
    print("Driver:", url.drivername)
    print("Password present:", bool(url.password))

    if url.drivername != "postgresql+psycopg":
        print("Driver check: FAIL")
        return

    if is_supabase:
        checks = {
            "Hostname": bool(url.host and url.host.endswith(".pooler.supabase.com")),
            "Username": bool(url.username and url.username.startswith("postgres.")),
            "Database": url.database == "postgres",
            "Port": url.port == 5432,
            "SSL mode": url.query.get("sslmode") == "require",
        }

        for key, passed in checks.items():
            print(f"{key}: {'PASS' if passed else 'FAIL'}")

        if not all(checks.values()):
            print("Connection: NOT TESTED")
            return

    try:
        engine = create_engine(
            url,
            pool_pre_ping=True,
            connect_args={"connect_timeout": 10},
        )
    except SQLAlchemyError as error:
        print("Engine creation: FAIL")
        print("Error category:", type(error).__name__)
        return

    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1")).scalar()
            print("SELECT 1:", result)
            print("Connection:", "PASS" if result == 1 else "FAIL")
    except SQLAlchemyError as error:
        print("Connection: FAIL")
        print("Error category:", type(error).__name__)

        original = getattr(error, "orig", error)
        sqlstate = getattr(original, "sqlstate", None)
        safe_message = str(original).lower()

        print("SQLSTATE:", sqlstate or "Unavailable")

        if sqlstate == "28P01" or "password authentication failed" in safe_message:
            print("Diagnosis: PostgreSQL password authentication failed.")
        elif (
            "getaddrinfo failed" in safe_message or "could not translate host name" in safe_message
        ):
            print("Diagnosis: PostgreSQL hostname could not be resolved.")
        elif "timeout" in safe_message or "timed out" in safe_message:
            print("Diagnosis: PostgreSQL connection timed out.")
        elif "connection refused" in safe_message:
            print("Diagnosis: PostgreSQL server refused the connection.")
        elif "ssl" in safe_message or "tls" in safe_message or "certificate" in safe_message:
            print("Diagnosis: PostgreSQL TLS negotiation failed.")
        else:
            print(
                "Diagnosis: PostgreSQL connection failed; inspect the error category "
                "and SQLSTATE without sharing connection credentials."
            )
    finally:
        engine.dispose()


if not ENV_FILE.exists():
    raise FileNotFoundError(".env.dev not found in BWP root")

load_dotenv(ENV_FILE, override=True)

check_database("LOCAL SOURCE DATABASE", "SOURCE_DATABASE_URL")
check_database("SUPABASE DATABASE", "DATABASE_URL", True)
