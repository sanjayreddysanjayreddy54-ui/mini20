import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from session import UPLOADS_DIR
from analysis import Analysis
from backend_app_models__dataset import Dataset
from profiling import (
    ColumnProfile,
    NumericStats,
    CategoryTopValue,
    CategorySummary,
    DateColumnSummary,
    QualityWarning,
    QualityDeduction,
    DataQualityReport,
    DatasetProfileResponse,
)
from dataset_service import get_dataset_by_id, read_dataset_file


def get_utc_now():
    return datetime.now(timezone.utc)


def detect_if_id_column(col_name: str, unique_count: int, row_count: int, is_numeric: bool, is_float: bool) -> bool:
    """Detects whether a column behaves like an entity primary key or unique identifier."""
    name_lower = col_name.lower().strip()
    # Name-based heuristic
    if re.search(r"(^id$|_id$|^id_|\bid\b|uuid|guid|key|code|slug|number|no$)", name_lower):
        return True
    # Cardinality-based heuristic: 100% unique in a multi-row table, but not a continuous measurement (float)
    if row_count >= 5 and unique_count == row_count and not is_float:
        return True
    return False


def detect_if_date_column(col_name: str, series: pd.Series) -> bool:
    """Infers if a series contains temporal/date data either by type or parseability."""
    if pd.api.types.is_datetime64_any_dtype(series):
        return True

    name_lower = col_name.lower().strip()
    date_keywords = ["date", "time", "timestamp", "created", "updated", "year", "month", "day", "dob", "period"]
    has_date_name = any(kw in name_lower for kw in date_keywords)

    if not pd.api.types.is_numeric_dtype(series) and not pd.api.types.is_bool_dtype(series):
        # Check non-null sample
        sample = series.dropna().head(25)
        if len(sample) == 0:
            return False

        # If it looks like a date name or contains date-like patterns
        if has_date_name or any(re.search(r"\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{2,4}", str(val)) for val in sample):
            try:
                converted = pd.to_datetime(sample, errors="coerce")
                valid_ratio = converted.notna().sum() / len(sample)
                if valid_ratio >= 0.7:
                    return True
            except Exception:
                pass

    return False


def clean_sample_values(values: List[Any]) -> List[Any]:
    """Converts Pandas/NumPy types to standard JSON-serializable types."""
    clean = []
    for val in values:
        if pd.isna(val) or val is None:
            clean.append(None)
        elif isinstance(val, (np.integer, int)):
            clean.append(int(val))
        elif isinstance(val, (np.floating, float)):
            if np.isinf(val) or np.isnan(val):
                clean.append(None)
            else:
                clean.append(round(float(val), 4))
        elif isinstance(val, (datetime, pd.Timestamp)):
            clean.append(val.isoformat())
        else:
            clean.append(str(val))
    return clean


def calculate_data_quality(
    df: pd.DataFrame,
    columns_info: List[ColumnProfile],
    row_count: int,
    column_count: int,
    duplicate_rows: int,
) -> DataQualityReport:
    """
    Computes a transparent 0-100 Data Quality Health Score with itemized deductions
    and actionable hygiene warnings.
    """
    total_cells = row_count * column_count
    total_missing = int(df.isna().sum().sum())
    overall_missing_pct = round((total_missing / total_cells * 100), 2) if total_cells > 0 else 0.0
    duplicate_pct = round((duplicate_rows / row_count * 100), 2) if row_count > 0 else 0.0

    high_missing_cols = [col.name for col in columns_info if col.missing_percentage >= 30.0]
    critical_missing_cols = [col.name for col in columns_info if col.missing_percentage >= 50.0]
    zero_variance_cols = [col.name for col in columns_info if col.unique_count <= 1 and row_count > 1]
    all_missing_cols = [col.name for col in columns_info if col.missing_percentage == 100.0]

    deductions: List[QualityDeduction] = []
    warnings: List[QualityWarning] = []

    # 1. Missing cell deduction (up to 30 points)
    if overall_missing_pct > 0:
        pts = min(30.0, round(overall_missing_pct * 0.5, 1))
        deductions.append(QualityDeduction(
            category="Missing Values",
            points_deducted=pts,
            reason=f"{overall_missing_pct}% of total data cells are empty ({total_missing:,} missing values)."
        ))

    # 2. Critical missing columns deduction (up to 20 points, 5 pts per column)
    if critical_missing_cols:
        pts = min(20.0, float(len(critical_missing_cols) * 5.0))
        deductions.append(QualityDeduction(
            category="High-Missing Columns",
            points_deducted=pts,
            reason=f"{len(critical_missing_cols)} column(s) have over 50% missing data ({', '.join(critical_missing_cols[:3])})."
        ))
        for col_name in critical_missing_cols:
            warnings.append(QualityWarning(
                type="missing",
                severity="critical",
                column=col_name,
                message=f"Column '{col_name}' has >50% missing values. Consider imputation or dropping."
            ))
    elif high_missing_cols:
        for col_name in high_missing_cols:
            warnings.append(QualityWarning(
                type="missing",
                severity="warning",
                column=col_name,
                message=f"Column '{col_name}' has >30% missing values."
            ))

    # 3. Duplicate rows deduction (up to 20 points)
    if duplicate_rows > 0:
        pts = min(20.0, max(2.0, round(duplicate_pct * 0.75, 1)))
        deductions.append(QualityDeduction(
            category="Duplicate Records",
            points_deducted=pts,
            reason=f"Found {duplicate_rows:,} duplicate row(s) ({duplicate_pct}% of dataset)."
        ))
        warnings.append(QualityWarning(
            type="duplicate",
            severity="warning" if duplicate_pct < 10 else "critical",
            column=None,
            message=f"{duplicate_rows:,} exact duplicate rows found ({duplicate_pct}%). Deduplication recommended."
        ))

    # 4. Zero variance / constant columns deduction (up to 15 points)
    if zero_variance_cols:
        pts = min(15.0, float(len(zero_variance_cols) * 5.0))
        deductions.append(QualityDeduction(
            category="Zero Variance",
            points_deducted=pts,
            reason=f"{len(zero_variance_cols)} column(s) have identical or constant values across all rows."
        ))
        for col_name in zero_variance_cols:
            warnings.append(QualityWarning(
                type="variance",
                severity="warning",
                column=col_name,
                message=f"Column '{col_name}' has 0 or 1 unique value across all records."
            ))

    # 5. Empty columns check
    if all_missing_cols:
        for col_name in all_missing_cols:
            warnings.append(QualityWarning(
                type="missing",
                severity="critical",
                column=col_name,
                message=f"Column '{col_name}' is completely empty (100% null)."
            ))

    # 6. Date column check (informational)
    has_date = any(col.is_date for col in columns_info)
    if not has_date:
        warnings.append(QualityWarning(
            type="date",
            severity="info",
            column=None,
            message="No date or timestamp column detected. Time-series forecasting will be limited."
        ))

    # 7. ID column check (informational)
    id_cols = [col.name for col in columns_info if col.is_id]
    if id_cols:
        warnings.append(QualityWarning(
            type="id",
            severity="info",
            column=", ".join(id_cols),
            message=f"Detected identifier column(s): {', '.join(id_cols)}. Exclude from numerical aggregations."
        ))

    # Calculate final score
    total_deductions = sum(d.points_deducted for d in deductions)
    score = max(0, min(100, round(100.0 - total_deductions)))

    if score >= 90:
        grade = "Excellent"
        color = "emerald"
    elif score >= 75:
        grade = "Good"
        color = "blue"
    elif score >= 55:
        grade = "Fair"
        color = "amber"
    else:
        grade = "Poor"
        color = "rose"

    return DataQualityReport(
        score=score,
        grade=grade,
        color=color,
        total_cells=total_cells,
        total_missing_cells=total_missing,
        overall_missing_percentage=overall_missing_pct,
        duplicate_rows=duplicate_rows,
        duplicate_percentage=duplicate_pct,
        high_missing_columns=high_missing_cols,
        zero_variance_columns=zero_variance_cols,
        deductions=deductions,
        warnings=warnings,
    )


def compute_dataset_profile(dataset: Dataset) -> Dict[str, Any]:
    """
    Executes full Pandas analytical profiling on the dataset file.
    Returns a dictionary matching the DatasetProfileResponse schema.
    """
    file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)
    df = read_dataset_file(file_path, dataset.file_type)

    row_count = int(len(df))
    column_count = int(len(df.columns))

    if row_count == 0 or column_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot profile an empty dataset with 0 rows or 0 columns."
        )

    duplicate_rows = int(df.duplicated().sum())

    columns_profile: List[ColumnProfile] = []
    numeric_stats: List[NumericStats] = []
    categorical_summary: List[CategorySummary] = []
    date_summary: List[DateColumnSummary] = []

    numeric_cols: List[str] = []
    categorical_cols: List[str] = []
    date_cols: List[str] = []

    for col in df.columns:
        col_str = str(col)
        series = df[col]

        missing_count = int(series.isna().sum())
        missing_pct = round((missing_count / row_count * 100), 2)
        unique_count = int(series.nunique(dropna=True))
        unique_pct = round((unique_count / row_count * 100), 2)

        is_numeric = bool(pd.api.types.is_numeric_dtype(series))
        is_float = bool(pd.api.types.is_float_dtype(series))
        is_bool = bool(pd.api.types.is_bool_dtype(series))
        is_date = detect_if_date_column(col_str, series)
        is_id = detect_if_id_column(col_str, unique_count, row_count, is_numeric, is_float)

        if is_date:
            friendly_type = "DateTime"
            date_cols.append(col_str)
        elif is_numeric:
            friendly_type = "Numeric"
            numeric_cols.append(col_str)
        elif is_bool:
            friendly_type = "Boolean"
            categorical_cols.append(col_str)
        else:
            friendly_type = "Categorical"
            categorical_cols.append(col_str)

        # Non-null sample values
        samples = series.dropna().head(3).tolist()
        sample_values = clean_sample_values(samples)

        columns_profile.append(ColumnProfile(
            name=col_str,
            data_type=str(series.dtype),
            friendly_type=friendly_type,
            missing_count=missing_count,
            missing_percentage=missing_pct,
            unique_count=unique_count,
            unique_percentage=unique_pct,
            is_id=is_id,
            is_date=is_date,
            is_numeric=is_numeric,
            sample_values=sample_values,
        ))

        # Numeric Statistics
        if is_numeric and not is_bool:
            valid_series = series.dropna()
            if len(valid_series) > 0:
                q25 = float(valid_series.quantile(0.25))
                q75 = float(valid_series.quantile(0.75))
                iqr = round(q75 - q25, 4)

                numeric_stats.append(NumericStats(
                    column=col_str,
                    count=int(len(valid_series)),
                    mean=round(float(valid_series.mean()), 4),
                    std=round(float(valid_series.std()), 4) if len(valid_series) > 1 else 0.0,
                    min=round(float(valid_series.min()), 4),
                    q25=round(q25, 4),
                    median=round(float(valid_series.median()), 4),
                    q75=round(q75, 4),
                    max=round(float(valid_series.max()), 4),
                    iqr=iqr,
                ))

        # Categorical Summary
        if not is_numeric and not is_date:
            valid_series = series.dropna()
            if len(valid_series) > 0:
                top_counts = valid_series.value_counts().head(5)
                top_values = [
                    CategoryTopValue(
                        value=str(val),
                        count=int(cnt),
                        percentage=round((cnt / len(valid_series) * 100), 1)
                    )
                    for val, cnt in top_counts.items()
                ]
                categorical_summary.append(CategorySummary(
                    column=col_str,
                    unique_count=unique_count,
                    top_values=top_values
                ))

        # Date Summary
        if is_date:
            try:
                parsed_dates = pd.to_datetime(series.dropna(), errors="coerce").dropna()
                if len(parsed_dates) > 0:
                    min_d = parsed_dates.min()
                    max_d = parsed_dates.max()
                    date_range = (max_d - min_d).days
                    date_summary.append(DateColumnSummary(
                        column=col_str,
                        min_date=min_d.strftime("%Y-%m-%d"),
                        max_date=max_d.strftime("%Y-%m-%d"),
                        date_range_days=date_range
                    ))
            except Exception:
                pass

    # Calculate Data Quality Report
    quality_report = calculate_data_quality(
        df=df,
        columns_info=columns_profile,
        row_count=row_count,
        column_count=column_count,
        duplicate_rows=duplicate_rows,
    )

    profile_dict = {
        "dataset_id": dataset.id,
        "filename": dataset.original_filename or dataset.filename,
        "file_type": dataset.file_type,
        "file_size": dataset.file_size,
        "row_count": row_count,
        "column_count": column_count,
        "uploaded_at": dataset.uploaded_at.isoformat(),
        "analyzed_at": get_utc_now().isoformat(),
        "numeric_columns": numeric_cols,
        "categorical_columns": categorical_cols,
        "date_columns": date_cols,
        "columns": [col.model_dump() for col in columns_profile],
        "statistics": [stat.model_dump() for stat in numeric_stats],
        "categorical_summary": [cat.model_dump() for cat in categorical_summary],
        "date_summary": [d.model_dump() for d in date_summary],
        "quality": quality_report.model_dump(),
    }

    return profile_dict


def get_or_create_dataset_profile(
    db: Session,
    dataset_id: int,
    user_id: int,
    force_refresh: bool = False
) -> Dict[str, Any]:
    """
    Retrieves the dataset profile from database cache (`analyses` table)
    or computes it automatically and persists the result.
    Enforces user isolation.
    """
    dataset = get_dataset_by_id(db, dataset_id, user_id)

    # Check cache unless force_refresh is requested
    if not force_refresh:
        cached_analysis = db.query(Analysis).filter(
            Analysis.dataset_id == dataset.id,
            Analysis.analysis_type == "dataset_profile"
        ).first()

        if cached_analysis and cached_analysis.result:
            try:
                data = json.loads(cached_analysis.result)
                return data
            except Exception:
                pass

    # Compute fresh profile
    profile_data = compute_dataset_profile(dataset)

    # Store or update in Analysis model
    existing_record = db.query(Analysis).filter(
        Analysis.dataset_id == dataset.id,
        Analysis.analysis_type == "dataset_profile"
    ).first()

    result_json = json.dumps(profile_data)

    if existing_record:
        existing_record.result = result_json
        existing_record.created_at = get_utc_now()
    else:
        new_analysis = Analysis(
            dataset_id=dataset.id,
            analysis_type="dataset_profile",
            result=result_json,
            created_at=get_utc_now(),
        )
        db.add(new_analysis)

    db.commit()
    return profile_data


def get_columns_profiling_info(db: Session, dataset_id: int, user_id: int) -> List[Dict[str, Any]]:
    """Returns only the column profiling overview list."""
    profile = get_or_create_dataset_profile(db, dataset_id, user_id)
    return profile.get("columns", [])


def get_statistics_info(db: Session, dataset_id: int, user_id: int) -> Dict[str, Any]:
    """Returns statistical summaries for numeric, categorical, and date dimensions."""
    profile = get_or_create_dataset_profile(db, dataset_id, user_id)
    return {
        "dataset_id": dataset_id,
        "row_count": profile.get("row_count", 0),
        "numeric_columns": profile.get("numeric_columns", []),
        "statistics": profile.get("statistics", []),
        "categorical_summary": profile.get("categorical_summary", []),
        "date_summary": profile.get("date_summary", []),
    }


def get_quality_info(db: Session, dataset_id: int, user_id: int) -> Dict[str, Any]:
    """Returns data quality health score, grade, warnings, and deductions."""
    profile = get_or_create_dataset_profile(db, dataset_id, user_id)
    return profile.get("quality", {})
