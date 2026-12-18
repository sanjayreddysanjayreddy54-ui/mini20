from fastapi import APIRouter
from backend_app_api_v1__health import router as health_router
from backend_app_api_v1__auth import router as auth_router
from datasets import router as datasets_router
from backend_app_api_v1__analytics import router as analytics_router
from backend_app_api_v1__assistant import router as assistant_router

api_v1_router = APIRouter(prefix="/api/v1")
api_v1_router.include_router(health_router, prefix="", tags=["Health"])
api_v1_router.include_router(auth_router, prefix="/auth", tags=["Authentication"])
api_v1_router.include_router(datasets_router, prefix="/datasets", tags=["Datasets"])
api_v1_router.include_router(analytics_router, prefix="/analytics", tags=["Analytics"])
api_v1_router.include_router(assistant_router, prefix="/assistant", tags=["Assistant"])

__all__ = ["api_v1_router"]
