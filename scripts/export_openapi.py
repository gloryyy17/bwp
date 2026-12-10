"""Reproducible OpenAPI schema exporter writing to `docs/openapi.json`."""

import json
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

# Ensure schema generation works in CI/local environments without real secrets.
os.environ.setdefault("ENVIRONMENT", "development")
os.environ.setdefault(
    "DATABASE_URL",
    "postgresql+psycopg://bwp_user:bwp_password@localhost:5432/bwp_db",
)
os.environ.setdefault("SECRET_KEY", "openapi-export-placeholder-secret-key-32c")
os.environ.setdefault("PAYMENT_WEBHOOK_SECRET", "openapi-export-placeholder-webhook-32c")
os.environ.setdefault("ALLOWED_ORIGINS", "http://localhost:3000")
os.environ.setdefault("MOCK_MODE", "true")


def export_openapi(output_path: Path | None = None) -> Path:
    """Generate and write formatted OpenAPI JSON deterministically."""
    from app.main import app

    target = output_path or (PROJECT_ROOT / "docs" / "openapi.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    schema = app.openapi()
    formatted = json.dumps(schema, indent=2, sort_keys=True) + "\n"
    target.write_text(formatted, encoding="utf-8")
    return target


if __name__ == "__main__":
    written = export_openapi()
    print(f"Exported OpenAPI schema to {written}")
