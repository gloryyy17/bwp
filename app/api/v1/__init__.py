"""API v1 router aggregating domain and contract-mock endpoints."""

from fastapi import APIRouter

from app.api.v1.admin import router as admin_router
from app.api.v1.causes import router as causes_router
from app.api.v1.kyc import router as kyc_router
from app.api.v1.mock import router as mock_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(admin_router)
api_v1_router.include_router(causes_router)
api_v1_router.include_router(kyc_router)
api_v1_router.include_router(mock_router)

__all__ = ["api_v1_router"]
