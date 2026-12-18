import json
import re
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from session import UPLOADS_DIR
from analysis import Analysis
from backend_app_models__dataset import Dataset
from dataset_service import read_dataset_file
from profiling_service import (
    clean_sample_values,
    detect_if_date_column,
    detect_if_id_column,
    get_utc_now,
)


def _safe_float(value: Any, decimals: int = 4) -> Optional[float]:
    """Safely converts a scalar to a finite rounded float, or None if not calculable."""
    try:
        if value is None or pd.isna(value):
            return None
        num = float(value)
        if not np.isfinite(num):
            return None
        return round(num, decimals)
    except Exception:
        return None


def _normalize_col_name(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _find_matching_column(
    candidates: List[Tuple[str, pd.Series]],
    patterns: List[str],
    exclude: Optional[set] = None,
) -> Optional[Tuple[str, pd.Series]]:
    """Finds the best matching column by exact normalized name first, then token/substring."""
    excluded = exclude or set()
    normalized = [(col_name, _normalize_col_name(col_name), series) for col_name, series in candidates if col_name not in excluded]

    for pattern in patterns:
        for col_name, norm, series in normalized:
            if norm == pattern:
                return col_name, series

    for pattern in patterns:
        for col_name, norm, series in normalized:
            tokens = norm.split("_")
            if pattern in tokens or pattern in norm:
                return col_name, series

    return None


def _detect_kpis(
    col_series_map: List[Tuple[str, pd.Series]],
    numeric_set: set,
    categorical_set: set,
) -> List[Dict[str, Any]]:
    """
    Dynamically detects business KPIs from actual dataset columns and types.
    Only includes KPIs when matching columns and valid values exist.
    """
    kpis: List[Dict[str, Any]] = []
    numeric_candidates = [(name, s) for name, s in col_series_map if name in numeric_set]
    categorical_candidates = [(name, s) for name, s in col_series_map if name in categorical_set]
    all_candidates = col_series_map

    used_numeric_cols: set = set()
    primary_value_total: Optional[float] = None
    primary_value_col: Optional[str] = None

    # 1 & 2. Revenue KPIs
    rev_match = _find_matching_column(
        numeric_candidates,
        ["total_revenue", "revenue", "net_revenue", "gross_revenue", "rev"],
    )
    if rev_match:
        col_name, series = rev_match
        clean = series.replace([np.inf, -np.inf], np.nan).dropna()
        if len(clean) > 0:
            total_rev = _safe_float(clean.sum(), 2)
            avg_rev = _safe_float(clean.mean(), 2)
            if total_rev is not None:
                kpis.append({
                    "key": "total_revenue",
                    "label": "Total Revenue",
                    "value": total_rev,
                    "source_column": col_name,
                    "kpi_type": "numeric",
                })
                primary_value_total = total_rev
                primary_value_col = col_name
            if avg_rev is not None:
                kpis.append({
                    "key": "average_revenue",
                    "label": "Average Revenue",
                    "value": avg_rev,
                    "source_column": col_name,
                    "kpi_type": "numeric",
                })
            used_numeric_cols.add(col_name)

    # 3 & 4. Sales KPIs
    sales_match = _find_matching_column(
        numeric_candidates,
        ["total_sales", "sales", "sales_amount", "net_sales", "amount", "total_amount", "price", "unit_price"],
        exclude=used_numeric_cols,
    )
    if sales_match:
        col_name, series = sales_match
        clean = series.replace([np.inf, -np.inf], np.nan).dropna()
        if len(clean) > 0:
            total_sales = _safe_float(clean.sum(), 2)
            avg_sales = _safe_float(clean.mean(), 2)
            if total_sales is not None:
                kpis.append({
                    "key": "total_sales",
                    "label": "Total Sales",
                    "value": total_sales,
                    "source_column": col_name,
                    "kpi_type": "numeric",
                })
                if primary_value_total is None:
                    primary_value_total = total_sales
                    primary_value_col = col_name
            if avg_sales is not None:
                kpis.append({
                    "key": "average_sales",
                    "label": "Average Sales",
                    "value": avg_sales,
                    "source_column": col_name,
                    "kpi_type": "numeric",
                })
            used_numeric_cols.add(col_name)

    # 5. Total Orders & 6. Average Order Value
    total_orders: Optional[int] = None
    orders_source_col: Optional[str] = None

    orders_num_match = _find_matching_column(
        numeric_candidates,
        ["total_orders", "orders", "order_count", "num_orders"],
        exclude=used_numeric_cols,
    )
    if orders_num_match:
        col_name, series = orders_num_match
        clean = series.replace([np.inf, -np.inf], np.nan).dropna()
        if len(clean) > 0:
            val = _safe_float(clean.sum(), 0)
            if val is not None and val >= 0:
                total_orders = int(val)
                orders_source_col = col_name
    else:
        order_id_match = _find_matching_column(
            all_candidates,
            ["order_id", "order_no", "order_number", "invoice_id", "transaction_id"],
        )
        if order_id_match:
            col_name, series = order_id_match
            unique_orders = int(series.dropna().nunique())
            if unique_orders > 0:
                total_orders = unique_orders
                orders_source_col = col_name

    if total_orders is not None and orders_source_col is not None:
        kpis.append({
            "key": "total_orders",
            "label": "Total Orders",
            "value": total_orders,
            "source_column": orders_source_col,
            "kpi_type": "count",
        })
        if primary_value_total is not None and primary_value_col is not None and total_orders > 0:
            aov = _safe_float(primary_value_total / total_orders, 2)
            if aov is not None:
                kpis.append({
                    "key": "average_order_value",
                    "label": "Average Order Value",
                    "value": aov,
                    "source_column": primary_value_col,
                    "kpi_type": "numeric",
                })

    # 7. Top Category
    cat_match = _find_matching_column(
        categorical_candidates,
        ["category", "product_category", "item_category", "segment", "department", "cat"],
    )
    if cat_match:
        col_name, series = cat_match
        valid = series.dropna().astype(str)
        if len(valid) > 0:
            top_val = str(valid.value_counts().index[0])
            kpis.append({
                "key": "top_category",
                "label": "Top Category",
                "value": top_val,
                "source_column": col_name,
                "kpi_type": "categorical",
            })

    # 8. Top Product
    prod_match = _find_matching_column(
        categorical_candidates,
        ["product", "product_name", "item", "item_name", "sku", "goods"],
    )
    if prod_match:
        col_name, series = prod_match
        valid = series.dropna().astype(str)
        if len(valid) > 0:
            top_val = str(valid.value_counts().index[0])
            kpis.append({
                "key": "top_product",
                "label": "Top Product",
                "value": top_val,
                "source_column": col_name,
                "kpi_type": "categorical",
            })

    # 9. Top Region
    reg_match = _find_matching_column(
        categorical_candidates,
        ["region", "area", "territory", "zone", "country", "state", "city", "location", "market"],
    )
    if reg_match:
        col_name, series = reg_match
        valid = series.dropna().astype(str)
        if len(valid) > 0:
            top_val = str(valid.value_counts().index[0])
            kpis.append({
                "key": "top_region",
                "label": "Top Region",
                "value": top_val,
                "source_column": col_name,
                "kpi_type": "categorical",
            })

    return kpis


def _recommend_charts(
    col_series_map: List[Tuple[str, pd.Series]],
    numeric_columns: List[str],
    categorical_columns: List[str],
    date_columns: List[str],
    id_columns: set,
    unique_values: Dict[str, int],
) -> List[Dict[str, Any]]:
    """
    Recommends a small, deduplicated list of charts based on actual column types:
    1. Date/time + numeric -> Line Chart
    2. Categorical + numeric -> Bar Chart
    3. Numeric + numeric -> Scatter Chart
    4. Single categorical -> Bar or Pie Chart
    5. Single numeric -> Histogram
    """
    series_lookup = {name: s for name, s in col_series_map}

    valid_dates = [
        col for col in date_columns
        if col in series_lookup and int(series_lookup[col].dropna().shape[0]) >= 2
    ]
    valid_numerics = [
        col for col in numeric_columns
        if col not in id_columns
        and col in series_lookup
        and int(series_lookup[col].replace([np.inf, -np.inf], np.nan).dropna().shape[0]) >= 1
    ]
    if not valid_numerics:
        valid_numerics = [
            col for col in numeric_columns
            if col in series_lookup
            and int(series_lookup[col].replace([np.inf, -np.inf], np.nan).dropna().shape[0]) >= 1
        ]

    valid_cats = [
        col for col in categorical_columns
        if col not in id_columns
        and unique_values.get(col, 0) >= 1
        and col in series_lookup
        and int(series_lookup[col].dropna().shape[0]) >= 1
    ]
    # Prefer lower-cardinality categoricals first for cleaner charts
    valid_cats.sort(key=lambda c: (unique_values.get(c, 0) > 20, unique_values.get(c, 0)))

    recommendations: List[Dict[str, Any]] = []
    seen = set()

    def add_rec(chart_type: str, title: str, x_col: str, y_col: Optional[str] = None) -> None:
        key = (chart_type, x_col, y_col)
        if key not in seen and len(recommendations) < 6:
            seen.add(key)
            recommendations.append({
                "chart_type": chart_type,
                "title": title,
                "x_column": x_col,
                "y_column": y_col,
            })

    # 1. Date/time + numeric -> Line Chart
    if valid_dates and valid_numerics:
        add_rec("line", f"{valid_numerics[0]} Over {valid_dates[0]}", valid_dates[0], valid_numerics[0])

    # 2. Categorical + numeric -> Bar Chart
    if valid_cats and valid_numerics:
        add_rec("bar", f"{valid_numerics[0]} by {valid_cats[0]}", valid_cats[0], valid_numerics[0])

    # 3. Numeric + numeric -> Scatter Chart
    if len(valid_numerics) >= 2:
        add_rec("scatter", f"{valid_numerics[1]} vs {valid_numerics[0]}", valid_numerics[0], valid_numerics[1])

    # 4. Single categorical -> Pie (<= 6 unique) or Bar (> 6 unique)
    if valid_cats:
        cat_col = valid_cats[0]
        single_cat_type = "pie" if unique_values.get(cat_col, 0) <= 6 else "bar"
        add_rec(single_cat_type, f"Distribution of {cat_col}", cat_col, None)

    # 5. Single numeric -> Histogram
    if valid_numerics:
        add_rec("histogram", f"Distribution of {valid_numerics[0]}", valid_numerics[0], None)

    return recommendations


def verify_dataset_ownership(db: Session, dataset_id: int, user_id: int) -> Dataset:
    """
    Verifies that a dataset exists (404 if not) and belongs to the
    authenticated user (403 if owned by someone else).
    """
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found.",
        )

    if dataset.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this dataset.",
        )

    return dataset


def analyze_dataset(db: Session, dataset_id: int, user_id: int) -> Dict[str, Any]:
    """
    Runs dynamic dataset analytics on the actual uploaded dataset:
    - Verifies existence (404) and ownership (403)
    - Loads the uploaded CSV/XLSX dataset via existing dataset utilities
    - Calculates total rows, total columns, missing-value count, duplicate-row count,
      unique-value counts, numeric statistics, and categorical distributions
    - Persists the analysis summary in the `analyses` table
    """
    dataset = verify_dataset_ownership(db=db, dataset_id=dataset_id, user_id=user_id)

    try:
        file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)
        df = read_dataset_file(file_path, dataset.file_type)

        row_count = int(len(df))
        column_count = int(len(df.columns))

        if row_count == 0 or column_count == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot analyze an empty dataset with 0 rows or 0 columns.",
            )

        duplicate_rows = int(df.duplicated().sum())
        duplicate_pct = round((duplicate_rows / row_count * 100), 2) if row_count > 0 else 0.0

        total_cells = row_count * column_count
        total_missing_cells = int(df.isna().sum().sum())
        overall_missing_pct = round((total_missing_cells / total_cells * 100), 2) if total_cells > 0 else 0.0

        missing_by_column: Dict[str, int] = {}
        unique_values: Dict[str, int] = {}
        numeric_columns: List[str] = []
        categorical_columns: List[str] = []
        date_columns: List[str] = []
        columns_info: List[Dict[str, Any]] = []
        numeric_statistics: List[Dict[str, Any]] = []
        categorical_information: List[Dict[str, Any]] = []
        date_summary: List[Dict[str, Any]] = []
        col_series_map: List[Tuple[str, pd.Series]] = []

        for idx, raw_col in enumerate(df.columns):
            col_name = str(raw_col) if raw_col is not None and str(raw_col) != "" else f"column_{idx}"
            # Ensure unique key if duplicate column headers exist
            if col_name in missing_by_column:
                col_name = f"{col_name}_{idx}"

            series = df.iloc[:, idx]
            col_series_map.append((col_name, series))

            missing_count = int(series.isna().sum())
            missing_pct = round((missing_count / row_count * 100), 2) if row_count > 0 else 0.0
            unique_count = int(series.nunique(dropna=True))
            unique_pct = round((unique_count / row_count * 100), 2) if row_count > 0 else 0.0

            missing_by_column[col_name] = missing_count
            unique_values[col_name] = unique_count

            is_numeric = bool(pd.api.types.is_numeric_dtype(series))
            is_float = bool(pd.api.types.is_float_dtype(series))
            is_bool = bool(pd.api.types.is_bool_dtype(series))
            is_date = detect_if_date_column(col_name, series)
            is_id = detect_if_id_column(col_name, unique_count, row_count, is_numeric, is_float)

            if is_date:
                friendly_type = "DateTime"
                date_columns.append(col_name)
            elif is_numeric and not is_bool:
                friendly_type = "Numeric"
                numeric_columns.append(col_name)
            elif is_bool:
                friendly_type = "Boolean"
                categorical_columns.append(col_name)
            else:
                friendly_type = "Categorical"
                categorical_columns.append(col_name)

            samples = series.dropna().head(3).tolist()
            columns_info.append({
                "name": col_name,
                "data_type": str(series.dtype),
                "friendly_type": friendly_type,
                "missing_count": missing_count,
                "missing_percentage": missing_pct,
                "unique_count": unique_count,
                "unique_percentage": unique_pct,
                "is_id": is_id,
                "is_date": is_date,
                "is_numeric": is_numeric and not is_bool,
                "sample_values": clean_sample_values(samples),
            })

            # Numeric column statistics (count, mean, median, min, max, std + quartiles)
            if is_numeric and not is_bool:
                clean_numeric = series.replace([np.inf, -np.inf], np.nan).dropna()
                valid_count = int(len(clean_numeric))
                if valid_count > 0:
                    q25 = _safe_float(clean_numeric.quantile(0.25))
                    q75 = _safe_float(clean_numeric.quantile(0.75))
                    iqr = round(q75 - q25, 4) if (q25 is not None and q75 is not None) else None
                    std_val = _safe_float(clean_numeric.std()) if valid_count > 1 else 0.0

                    numeric_statistics.append({
                        "column": col_name,
                        "count": valid_count,
                        "mean": _safe_float(clean_numeric.mean()),
                        "median": _safe_float(clean_numeric.median()),
                        "min": _safe_float(clean_numeric.min()),
                        "max": _safe_float(clean_numeric.max()),
                        "std": std_val,
                        "q25": q25,
                        "q75": q75,
                        "iqr": iqr,
                    })
                else:
                    numeric_statistics.append({
                        "column": col_name,
                        "count": 0,
                        "mean": None,
                        "median": None,
                        "min": None,
                        "max": None,
                        "std": None,
                        "q25": None,
                        "q75": None,
                        "iqr": None,
                    })

            # Basic categorical distributions for suitable categorical columns
            if (not is_numeric or is_bool) and not is_date:
                valid_cat = series.dropna()
                is_suitable_cat = len(valid_cat) > 0 and not (is_id and unique_count == row_count and row_count > 10)
                if is_suitable_cat:
                    top_counts = valid_cat.astype(str).value_counts().head(5)
                    top_values = [
                        {
                            "value": str(val),
                            "count": int(cnt),
                            "percentage": round((int(cnt) / len(valid_cat) * 100), 1),
                        }
                        for val, cnt in top_counts.items()
                    ]
                    categorical_information.append({
                        "column": col_name,
                        "unique_count": unique_count,
                        "top_values": top_values,
                    })

            # Date span summary if date column detected
            if is_date:
                try:
                    parsed_dates = pd.to_datetime(series.dropna(), errors="coerce").dropna()
                    if len(parsed_dates) > 0:
                        min_d = parsed_dates.min()
                        max_d = parsed_dates.max()
                        date_summary.append({
                            "column": col_name,
                            "min_date": min_d.strftime("%Y-%m-%d"),
                            "max_date": max_d.strftime("%Y-%m-%d"),
                            "date_range_days": int((max_d - min_d).days),
                        })
                except Exception:
                    pass

        kpis = _detect_kpis(
            col_series_map=col_series_map,
            numeric_set=set(numeric_columns),
            categorical_set=set(categorical_columns),
        )

        id_columns = {col["name"] for col in columns_info if col.get("is_id")}
        chart_recommendations = _recommend_charts(
            col_series_map=col_series_map,
            numeric_columns=numeric_columns,
            categorical_columns=categorical_columns,
            date_columns=date_columns,
            id_columns=id_columns,
            unique_values=unique_values,
        )

        analytics_result: Dict[str, Any] = {
            "dataset_id": dataset.id,
            "filename": dataset.original_filename or dataset.filename,
            "file_type": dataset.file_type,
            "analyzed_at": get_utc_now().isoformat(),
            "row_count": row_count,
            "column_count": column_count,
            "duplicate_rows": duplicate_rows,
            "duplicate_percentage": duplicate_pct,
            "missing_values": {
                "total_missing_cells": total_missing_cells,
                "overall_missing_percentage": overall_missing_pct,
                "by_column": missing_by_column,
            },
            "numeric_columns": numeric_columns,
            "categorical_columns": categorical_columns,
            "date_columns": date_columns,
            "unique_values": unique_values,
            "numeric_statistics": numeric_statistics,
            "categorical_information": categorical_information,
            "date_summary": date_summary,
            "columns": columns_info,
            "kpis": kpis,
            "chart_recommendations": chart_recommendations,
        }

        existing_record = db.query(Analysis).filter(
            Analysis.dataset_id == dataset.id,
            Analysis.analysis_type == "analytics_summary",
        ).first()

        result_json = json.dumps(analytics_result)
        if existing_record:
            existing_record.result = result_json
            existing_record.created_at = get_utc_now()
        else:
            db.add(
                Analysis(
                    dataset_id=dataset.id,
                    analysis_type="analytics_summary",
                    result=result_json,
                    created_at=get_utc_now(),
                )
            )
        db.commit()

        return analytics_result

    except HTTPException:
        raise
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while analyzing the dataset.",
        )
