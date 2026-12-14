"""Top-level API v1 router aggregating all BWP domain endpoints."""

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    admin_auth,
    auth,
    causes,
    donations,
    kyc,
    media,
    mock,
    payments,
    referrals,
    transparency,
)

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth.router)
api_v1_router.include_router(admin_auth.router)
api_v1_router.include_router(kyc.router)
api_v1_router.include_router(causes.router)
api_v1_router.include_router(donations.router)
api_v1_router.include_router(payments.router)
api_v1_router.include_router(referrals.router)
api_v1_router.include_router(transparency.router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(media.router)
api_v1_router.include_router(mock.router)
api_router = api_v1_router
