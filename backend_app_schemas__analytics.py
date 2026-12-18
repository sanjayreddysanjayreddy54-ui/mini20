from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel

from profiling import (
    ColumnProfile,
    NumericStats,
    CategorySummary,
    DateColumnSummary,
)


class KPIItem(BaseModel):
    """Automatically detected business KPI from the uploaded dataset."""
    key: str
    label: str
    value: Any
    source_column: str
    kpi_type: str  # "numeric" | "count" | "categorical"


class ChartRecommendation(BaseModel):
    """Automatically recommended chart based on dataset column types."""
    chart_type: str  # "line" | "bar" | "scatter" | "pie" | "histogram"
    title: str
    x_column: str
    y_column: Optional[str] = None


class MissingValuesInfo(BaseModel):
    """Missing values summary across the dataset and per column."""
    total_missing_cells: int
    overall_missing_percentage: float
    by_column: Dict[str, int]


class DatasetAnalyticsResponse(BaseModel):
    """Clean JSON response for dataset analytics foundation."""
    dataset_id: int
    filename: str
    file_type: str
    analyzed_at: datetime
    row_count: int
    column_count: int
    duplicate_rows: int
    duplicate_percentage: float
    missing_values: MissingValuesInfo
    numeric_columns: List[str]
    categorical_columns: List[str]
    date_columns: List[str]
    unique_values: Dict[str, int]
    numeric_statistics: List[NumericStats]
    categorical_information: List[CategorySummary]
    date_summary: List[DateColumnSummary]
    columns: List[ColumnProfile]
    kpis: List[KPIItem] = []
    chart_recommendations: List[ChartRecommendation] = []
