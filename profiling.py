from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, ConfigDict


class ColumnProfile(BaseModel):
    """Profiling metrics for a single column."""
    name: str
    data_type: str
    friendly_type: str  # Numeric, Categorical, DateTime, Boolean
    missing_count: int
    missing_percentage: float
    unique_count: int
    unique_percentage: float
    is_id: bool
    is_date: bool
    is_numeric: bool
    sample_values: List[Any]


class NumericStats(BaseModel):
    """Five-number summary and central tendency metrics for a numeric column."""
    column: str
    count: int
    mean: Optional[float] = None
    std: Optional[float] = None
    min: Optional[float] = None
    q25: Optional[float] = None
    median: Optional[float] = None
    q75: Optional[float] = None
    max: Optional[float] = None
    iqr: Optional[float] = None


class CategoryTopValue(BaseModel):
    """Top frequency entry for a categorical variable."""
    value: str
    count: int
    percentage: float


class CategorySummary(BaseModel):
    """Summary of high-level category distribution."""
    column: str
    unique_count: int
    top_values: List[CategoryTopValue]


class DateColumnSummary(BaseModel):
    """Date span and range for a detected temporal column."""
    column: str
    min_date: Optional[str] = None
    max_date: Optional[str] = None
    date_range_days: Optional[int] = None


class QualityWarning(BaseModel):
    """Actionable warning regarding a potential data hygiene defect."""
    type: str  # 'missing', 'duplicate', 'variance', 'id', 'date', 'warning'
    severity: str  # 'info', 'warning', 'critical'
    column: Optional[str] = None
    message: str


class QualityDeduction(BaseModel):
    """Score breakdown explanation item."""
    category: str
    points_deducted: float
    reason: str


class DataQualityReport(BaseModel):
    """Composite data health score and hygiene evaluation."""
    score: int
    grade: str  # 'Excellent', 'Good', 'Fair', 'Poor'
    color: str  # 'emerald', 'blue', 'amber', 'rose'
    total_cells: int
    total_missing_cells: int
    overall_missing_percentage: float
    duplicate_rows: int
    duplicate_percentage: float
    high_missing_columns: List[str]
    zero_variance_columns: List[str]
    deductions: List[QualityDeduction]
    warnings: List[QualityWarning]


class DatasetProfileResponse(BaseModel):
    """Complete dataset profile and automated analytics payload."""
    dataset_id: int
    filename: str
    file_type: str
    file_size: int
    row_count: int
    column_count: int
    uploaded_at: datetime
    analyzed_at: datetime
    numeric_columns: List[str]
    categorical_columns: List[str]
    date_columns: List[str]
    columns: List[ColumnProfile]
    statistics: List[NumericStats]
    categorical_summary: List[CategorySummary]
    date_summary: List[DateColumnSummary]
    quality: DataQualityReport
