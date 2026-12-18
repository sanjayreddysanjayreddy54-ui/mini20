from datetime import datetime, timezone
from pydantic import BaseModel, Field


def get_utc_now():
    return datetime.now(timezone.utc)


class HealthCheckResponse(BaseModel):
    """Schema for API health status check."""
    status: str
    service: str
    version: str
    timestamp: datetime = Field(default_factory=get_utc_now)
    environment: str
