"""Integration tests for Admin Web MFA, live funds/image sync, media upload, and KYC."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.access import Role, UserRole
from app.models.user import AccountStatus, KYCStatus, User


def _create_admin(db_session: Session) -> User:
    roles: dict[str, Role] = {}
    for name in (
        "SUPER_ADMIN",
        "ADMIN",
        "KYC_REVIEWER",
        "CONTENT_ADMIN",
        "FINANCE_ADMIN",
        "DONOR",
    ):
        role = db_session.scalar(select(Role).where(Role.name == name))
        if role is None:
            role = Role(name=name, description=f"{name} role")
            db_session.add(role)
            db_session.flush()
        roles[name] = role

    admin = User(
        full_name="Test Sangha Admin",
        email="admin.sync@bwp.org",
        phone="+919876543200",
        password_hash=hash_password("Sangha#Admin2026!"),
        kyc_status=KYCStatus.APPROVED,
        account_status=AccountStatus.ACTIVE,
    )
    db_session.add(admin)
    db_session.flush()
    for role in roles.values():
        db_session.add(UserRole(user_id=admin.id, role_id=role.id))
    db_session.commit()
    return admin


def test_admin_mfa_cause_image_and_funds_live_sync(api_client, db_session: Session) -> None:
    """Admin cause image uploads and audited fund updates immediately sync to public APIs."""
    _create_admin(db_session)

    login_res = api_client.post(
        "/api/v1/auth/admin/login",
        json={"email": "admin.sync@bwp.org", "password": "Sangha#Admin2026!"},
    )
    assert login_res.status_code == 200, login_res.text
    challenge = login_res.json()
    assert challenge["mfa_required"] is True
    assert challenge["mock_otp_preview"]

    mfa_res = api_client.post(
        "/api/v1/auth/mfa/verify",
        json={"challenge_id": challenge["challenge_id"], "otp": challenge["mock_otp_preview"]},
    )
    assert mfa_res.status_code == 200, mfa_res.text
    token = mfa_res.json()["accessToken"]
    headers = {"Authorization": f"Bearer {token}"}

    # Upload a PNG banner image and verify retrieval
    png_bytes = b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
    upload_res = api_client.post(
        "/api/v1/media/upload",
        headers=headers,
        files={"file": ("banner.png", png_bytes, "image/png")},
    )
    assert upload_res.status_code == 201, upload_res.text
    image_url = upload_res.json()["url"]
    assert image_url.startswith("/api/v1/media/")
    assert api_client.get(image_url).status_code == 200

    # Create cause with image and goal
    create_res = api_client.post(
        "/api/v1/causes",
        headers=headers,
        json={
            "title": "Monastic Mobile Hospital",
            "description": "Mobile health clinic serving rural Buddhist viharas.",
            "category": "HEALTHCARE",
            "min_allocation_paise": 5000,
            "goal_paise": 30000000,
            "image_url": image_url,
        },
    )
    assert create_res.status_code == 201, create_res.text
    cause_id = create_res.json()["id"]

    # Update funds via audited admin endpoint (increase then adjust)
    funds_res = api_client.post(
        f"/api/v1/admin/causes/{cause_id}/funds",
        headers=headers,
        json={
            "goal_paise": 45000000,
            "target_collected_paise": 25000000,
            "target_utilized_paise": 10000000,
            "reason": "Institutional Sangha grant and Q1 medical camp bills",
        },
    )
    assert funds_res.status_code == 200, funds_res.text
    assert funds_res.json()["available_balance_paise"] == 15000000

    # Reduce admin grant via reversal and verify synced figures
    reduce_res = api_client.post(
        f"/api/v1/admin/causes/{cause_id}/funds",
        headers=headers,
        json={
            "target_collected_paise": 20000000,
            "reason": "Corrected pledge allocation",
        },
    )
    assert reduce_res.status_code == 200, reduce_res.text
    assert reduce_res.json()["total_collected_paise"] == 20000000
    assert reduce_res.json()["available_balance_paise"] == 10000000

    # Public /causes and /transparency/summary must match 100%
    public_causes = api_client.get("/api/v1/causes").json()
    matched = next(c for c in public_causes if c["id"] == cause_id)
    assert matched["image_url"] == image_url
    assert matched["goal_paise"] == 45000000
    assert matched["total_collected_paise"] == 20000000
    assert matched["total_utilized_paise"] == 10000000

    summary = api_client.get("/api/v1/transparency/summary").json()
    assert summary["total_collected_paise"] == 20000000
    assert summary["total_utilized_paise"] == 10000000
    assert summary["total_remaining_paise"] == 10000000

    # Verify Admin ledger and overview reflect changes
    overview = api_client.get("/api/v1/admin/overview", headers=headers).json()
    assert overview["total_donated_paise"] == 20000000
    ledger = api_client.get("/api/v1/admin/ledger", headers=headers).json()
    assert ledger["total"] >= 2
