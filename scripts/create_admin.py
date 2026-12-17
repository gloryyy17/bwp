"""Interactively create the first local SUPER_ADMIN account."""

import argparse
import getpass

from pydantic import ValidationError

from app.core.config import settings
from app.core.database import SessionLocal
from app.services.admin_bootstrap import create_initial_super_admin


def main() -> None:
    """Prompt for account details without echoing the password."""
    parser = argparse.ArgumentParser(description="Create the first BWP SUPER_ADMIN account.")
    parser.add_argument(
        "--confirm-production",
        action="store_true",
        help="Allow the one-time bootstrap in production after an interactive confirmation.",
    )
    args = parser.parse_args()

    if settings.ENVIRONMENT == "production":
        if not args.confirm_production:
            raise SystemExit(
                "Production bootstrap requires --confirm-production "
                "and an interactive confirmation."
            )
        confirmation = input('Type "CREATE INITIAL SUPER_ADMIN" to continue: ')
        if confirmation.strip() != "CREATE INITIAL SUPER_ADMIN":
            raise SystemExit("Production confirmation did not match; no account was created.")

    print("Create the initial BWP SUPER_ADMIN account.")
    full_name = input("Full name: ").strip()
    email = input("Email: ").strip()
    password = getpass.getpass("Password (min 8 characters): ")
    confirmation = getpass.getpass("Confirm password: ")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    try:
        with SessionLocal() as db:
            user = create_initial_super_admin(
                db,
                full_name=full_name,
                email=email,
                password=password,
            )
    except RuntimeError as exc:
        raise SystemExit(str(exc)) from exc
    except ValidationError as exc:
        messages = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors(include_input=False)
        )
        raise SystemExit(messages) from exc
    print(f"Created SUPER_ADMIN account for {user.email}.")


if __name__ == "__main__":
    main()
