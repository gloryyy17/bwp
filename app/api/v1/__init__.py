"""API v1 router aggregating all M0 and M1+ domain endpoints."""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.causes import router as causes_router
from app.api.v1.donations import router as donations_router
from app.api.v1.kyc import router as kyc_router
from app.api.v1.media import router as media_router
from app.api.v1.mock import router as mock_router
from app.api.v1.organizations import public_router as public_organizations_router
from app.api.v1.organizations import router as organizations_router
from app.api.v1.payments import router as payments_router
from app.api.v1.referrals import router as referrals_router
from app.api.v1.transparency import router as transparency_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(auth_router)
api_v1_router.include_router(referrals_router)
api_v1_router.include_router(kyc_router)
api_v1_router.include_router(causes_router)
api_v1_router.include_router(donations_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(mock_router)
api_v1_router.include_router(media_router)
api_v1_router.include_router(organizations_router)
api_v1_router.include_router(public_organizations_router)
api_v1_router.include_router(transparency_router)

__all__ = ["api_v1_router"]
