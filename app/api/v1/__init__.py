"""API v1 router aggregating domain and contract-mock endpoints."""

from fastapi import APIRouter

from app.api.v1.mock import router as mock_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(mock_router)

__all__ = ["api_v1_router"]
