from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict


class ColumnDetail(BaseModel):
    """Profiling details for a single dataset column."""
    name: str
    data_type: str
    missing_count: int
    missing_percentage: float


class DatasetResponse(BaseModel):
    """Schema for dataset metadata response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    filename: str
    original_filename: Optional[str] = None
    stored_filename: Optional[str] = None
    file_type: str
    row_count: int
    column_count: int
    file_size: int
    uploaded_at: datetime


class DatasetPreviewResponse(BaseModel):
    """Schema for comprehensive dataset preview and quality report."""
    dataset_id: int
    filename: str
    file_type: str
    file_size: int
    row_count: int
    column_count: int
    uploaded_at: datetime
    columns: List[str]
    data_types: Dict[str, str]
    column_details: List[ColumnDetail]
    missing_values_summary: Dict[str, int]
    total_missing_values: int
    duplicate_rows_count: int
    first_10_rows: List[Dict[str, Any]]
