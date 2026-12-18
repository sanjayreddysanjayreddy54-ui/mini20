import os
from datetime import datetime
from fastapi import APIRouter
from backend_app_schemas__health import HealthCheckResponse

router = APIRouter()


@router.get("/health", response_model=HealthCheckResponse, summary="Check API health")
async def health_check():
    """
    Returns the current operational status, service name, version, and environment.
    Used by the frontend to verify live backend communication.
    """
    return HealthCheckResponse(
        status="healthy",
        service=os.getenv("APP_NAME", "GenBI API"),
        version="1.0.0",
        timestamp=datetime.utcnow(),
        environment=os.getenv("APP_ENV", "development"),
    )
