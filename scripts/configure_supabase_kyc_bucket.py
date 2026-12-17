"""Create or verify the private Supabase bucket used for encrypted KYC objects."""

import sys

from app.core.config import get_settings
from app.services.kyc_storage import KYC_BUCKET, KYCObjectStorage, KYCStorageError


def main() -> None:
    storage: KYCObjectStorage | None = None
    try:
        storage = KYCObjectStorage.from_settings(get_settings())
        created = storage.ensure_private_bucket()
    except KYCStorageError:
        print(
            "Could not verify or create the private KYC bucket. Check the backend Supabase "
            "environment variables and bucket settings.",
            file=sys.stderr,
        )
        raise SystemExit(1) from None
    finally:
        if storage is not None:
            storage.close()

    action = "created" if created else "verified"
    print(f"Private Supabase bucket '{KYC_BUCKET}' {action}.")


if __name__ == "__main__":
    main()
