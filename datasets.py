from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Query, status
from sqlalchemy.orm import Session

from session import get_db
from user import User
from backend_app_schemas__dataset import DatasetResponse, DatasetPreviewResponse
from profiling import (
    DatasetProfileResponse,
    ColumnProfile,
    DataQualityReport,
)
from auth_service import get_current_user
from dataset_service import (
    save_and_process_upload,
    get_user_datasets,
    get_dataset_by_id,
    get_dataset_preview,
    get_dataset_rows,
    delete_dataset,
)
from profiling_service import (
    get_or_create_dataset_profile,
    get_columns_profiling_info,
    get_statistics_info,
    get_quality_info,
)
from trending_notifications_service import get_trending_notifications_for_user

router = APIRouter()


@router.get(
    "/notifications/trending",
    response_model=List[Dict[str, Any]],
    summary="Get trending item and sales notifications from user's uploaded datasets"
)
def get_trending_notifications(
    limit: int = Query(5, ge=1, le=20),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Computes trending item and sales alerts across the authenticated user's uploaded datasets."""
    return get_trending_notifications_for_user(db=db, user_id=current_user.id, limit=limit)


@router.post(
    "/upload",
    response_model=DatasetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and profile a business dataset (CSV or Excel)"
)
def upload_dataset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Accepts CSV or Excel files, validates format and size, stores on disk,
    detects row/column counts, and saves dataset metadata.
    """
    dataset = save_and_process_upload(file=file, current_user=current_user, db=db)
    return dataset


@router.get(
    "",
    response_model=List[DatasetResponse],
    summary="List all datasets for the authenticated user"
)
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns only datasets owned by the currently authenticated user."""
    return get_user_datasets(db=db, user_id=current_user.id)


@router.get(
    "/{dataset_id}",
    response_model=DatasetResponse,
    summary="Get metadata for a specific dataset"
)
def get_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetches metadata for a single dataset, verifying ownership."""
    return get_dataset_by_id(db=db, dataset_id=dataset_id, user_id=current_user.id)


@router.get(
    "/{dataset_id}/preview",
    response_model=DatasetPreviewResponse,
    summary="Get comprehensive preview, column profiling, and quality summary"
)
def preview_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Loads dataset, calculates missing values and duplicate rows,
    and returns first 10 rows for interactive table preview.
    """
    return get_dataset_preview(db=db, dataset_id=dataset_id, user_id=current_user.id)


@router.get(
    "/{dataset_id}/rows",
    response_model=Dict[str, Any],
    summary="View paginated rows of an uploaded dataset"
)
def view_dataset_rows(
    dataset_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    search: str = Query("", description="Optional text filter across columns"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns paginated rows of the authenticated user's uploaded dataset."""
    return get_dataset_rows(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        page=page,
        page_size=page_size,
        search=search,
    )


# =====================================================================
# Phase 4: Automated Dataset Profiling Endpoints
# =====================================================================

@router.get(
    "/{dataset_id}/profile",
    response_model=DatasetProfileResponse,
    summary="Get full automated dataset profile"
)
def get_dataset_profile(
    dataset_id: int,
    refresh: bool = Query(False, description="Force re-compute profile bypassing database cache"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Returns full automated dataset profile including dimensions,
    data types, numeric stats, category summaries, date ranges,
    and the comprehensive 0-100 Data Quality Health Score.
    """
    profile = get_or_create_dataset_profile(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        force_refresh=refresh,
    )
    return profile


@router.get(
    "/{dataset_id}/columns",
    response_model=List[ColumnProfile],
    summary="Get detailed column-by-column profiling information"
)
def get_dataset_columns(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns detected data types, missing counts, uniqueness, and ID/Date flags for each column."""
    return get_columns_profiling_info(db=db, dataset_id=dataset_id, user_id=current_user.id)


@router.get(
    "/{dataset_id}/statistics",
    response_model=Dict[str, Any],
    summary="Get statistical summary for numeric and categorical columns"
)
def get_dataset_statistics(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns min, max, mean, median, std dev, and quartiles for numeric attributes, and top values for categories."""
    return get_statistics_info(db=db, dataset_id=dataset_id, user_id=current_user.id)


@router.get(
    "/{dataset_id}/quality",
    response_model=DataQualityReport,
    summary="Get data quality health score and hygiene evaluation"
)
def get_dataset_quality(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns transparent 0-100 health score, grade, itemized deductions, and actionable warnings."""
    return get_quality_info(db=db, dataset_id=dataset_id, user_id=current_user.id)


@router.delete(
    "/{dataset_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a dataset and its physical file"
)
def remove_dataset(
    dataset_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permanently deletes dataset metadata and the file on disk."""
    delete_dataset(db=db, dataset_id=dataset_id, user_id=current_user.id)
    return {"message": "Dataset successfully deleted.", "dataset_id": dataset_id}
