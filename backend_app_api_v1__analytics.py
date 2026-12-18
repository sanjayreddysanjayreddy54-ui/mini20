from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from session import get_db
from user import User
from backend_app_schemas__analytics import DatasetAnalyticsResponse
from analytics_service import analyze_dataset
from auth_service import get_current_user

router = APIRouter()


@router.post(
    "/{dataset_id}/analyze",
    response_model=DatasetAnalyticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Run dynamic analytics on an uploaded dataset",
)
def run_dataset_analysis(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Executes dynamic dataset analytics for the authenticated user's dataset:
    - Verifies dataset existence (404) and ownership (403)
    - Loads the uploaded CSV/XLSX dataset
    - Calculates row count, column count, missing values, duplicates,
      numeric statistics, and categorical information
    """
    return analyze_dataset(db=db, dataset_id=dataset_id, user_id=current_user.id)
