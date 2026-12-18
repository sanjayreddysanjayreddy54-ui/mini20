import json
import re
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from session import UPLOADS_DIR
from analysis import Analysis
from backend_app_models__dataset import Dataset
from analytics_service import analyze_dataset
from dataset_service import read_dataset_file
from profiling_service import get_utc_now

_ITEM_PATTERNS = [
    "product_name", "product", "item_name", "item", "sku", "brand",
    "category", "product_category", "sub_category", "name",
]
_SALES_PATTERNS = [
    "total_sales", "sales", "sales_amount", "net_sales",
    "total_revenue", "revenue", "net_revenue", "gross_revenue",
    "amount", "total_amount", "discounted_selling_price", "discountedsellingprice",
    "unit_price", "price", "profit", "mrp",
]
_MONETARY_HINTS = {
    "revenue", "sales", "amount", "price", "profit", "cost", "income", "mrp", "spend", "value",
}


def _norm(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(name).lower()).strip("_")


def _find_col(candidates: List[str], patterns: List[str]) -> Optional[str]:
    norms = [(c, _norm(c)) for c in candidates]
    for pat in patterns:
        for col, n in norms:
            if n == pat:
                return col
    for pat in patterns:
        for col, n in norms:
            if pat in n.split("_") or pat in n:
                return col
    return None


def _is_monetary_col(col_name: Optional[str]) -> bool:
    if not col_name:
        return False
    n = col_name.lower()
    if any(skip in n for skip in ["pct", "%", "percent", "margin", "order_id", "count", "qty", "quantity", "units"]):
        return False
    return any(h in n for h in _MONETARY_HINTS)


def _compute_dataset_trending_summary(db: Session, dataset: Dataset, user_id: int) -> Optional[Dict[str, Any]]:
    """
    Computes (and caches in Analysis) the trending item & trending sale summary
    from an uploaded dataset dynamically without hardcoding column names.
    """
    cached_trending = (
        db.query(Analysis)
        .filter(
            Analysis.dataset_id == dataset.id,
            Analysis.analysis_type == "trending_summary",
        )
        .first()
    )
    if cached_trending and cached_trending.result:
        try:
            return json.loads(cached_trending.result)
        except Exception:
            pass

    analytics: Optional[Dict[str, Any]] = None
    cached_analytics = (
        db.query(Analysis)
        .filter(
            Analysis.dataset_id == dataset.id,
            Analysis.analysis_type == "analytics_summary",
        )
        .first()
    )
    if cached_analytics and cached_analytics.result:
        try:
            analytics = json.loads(cached_analytics.result)
        except Exception:
            analytics = None

    if analytics is None:
        try:
            analytics = analyze_dataset(db=db, dataset_id=dataset.id, user_id=user_id)
        except Exception:
            return None

    file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)
    df: Optional[pd.DataFrame] = None
    if file_path.exists():
        try:
            df = read_dataset_file(file_path, dataset.file_type)
        except Exception:
            df = None

    ds_name = dataset.original_filename or dataset.filename
    id_cols = {c.get("name") for c in analytics.get("columns", []) if c.get("is_id")}
    cat_cols = [c for c in analytics.get("categorical_columns", []) if c not in id_cols]
    num_cols = [c for c in analytics.get("numeric_columns", []) if c not in id_cols]
    date_cols = analytics.get("date_columns", [])
    kpis = analytics.get("kpis", [])

    # 1. Detect Trending Item / Top Product or Category
    item_col = _find_col(cat_cols, _ITEM_PATTERNS) or (cat_cols[0] if cat_cols else None)
    sales_col = _find_col(num_cols, _SALES_PATTERNS) or (num_cols[0] if num_cols else None)

    trending_item: Optional[Dict[str, Any]] = None
    if df is not None and not df.empty and item_col and item_col in df.columns:
        if sales_col and sales_col in df.columns:
            work = pd.DataFrame(
                {
                    "item": df[item_col].astype(str).str.strip(),
                    "metric": pd.to_numeric(df[sales_col], errors="coerce"),
                }
            ).dropna(subset=["item", "metric"])
            work = work[work["item"] != ""]
            if not work.empty:
                grouped = work.groupby("item")["metric"].agg(["sum", "count"]).sort_values(by="sum", ascending=False)
                top_name = str(grouped.index[0])
                top_sum = round(float(grouped.iloc[0]["sum"]), 2)
                top_orders = int(grouped.iloc[0]["count"])
                total_metric = float(work["metric"].sum())
                share = round((top_sum / total_metric) * 100.0, 2) if total_metric else 0.0
                trending_item = {
                    "item_name": top_name,
                    "item_column": item_col,
                    "metric_column": sales_col,
                    "metric_value": top_sum,
                    "is_monetary": _is_monetary_col(sales_col),
                    "order_count": top_orders,
                    "share_pct": share,
                }
        else:
            counts = df[item_col].dropna().astype(str).str.strip().value_counts()
            if not counts.empty:
                top_name = str(counts.index[0])
                cnt = int(counts.iloc[0])
                total_cnt = int(counts.sum())
                trending_item = {
                    "item_name": top_name,
                    "item_column": item_col,
                    "metric_column": None,
                    "metric_value": cnt,
                    "is_monetary": False,
                    "order_count": cnt,
                    "share_pct": round((cnt / total_cnt) * 100.0, 2) if total_cnt else 0.0,
                }

    if trending_item is None:
        cat_kpi = next((k for k in kpis if k.get("kpi_type") == "categorical"), None)
        if cat_kpi:
            trending_item = {
                "item_name": str(cat_kpi.get("value")),
                "item_column": cat_kpi.get("source_column") or "Category",
                "metric_column": None,
                "metric_value": None,
                "is_monetary": False,
                "order_count": None,
                "share_pct": None,
            }

    # 2. Detect Trending Sale / Peak Performance & Momentum
    trending_sale: Optional[Dict[str, Any]] = None
    sales_kpi = next(
        (k for k in kpis if k.get("key") in {"total_sales", "total_revenue"}),
        next((k for k in kpis if k.get("kpi_type") == "numeric"), None),
    )

    peak_period: Optional[str] = None
    peak_value: Optional[float] = None
    trend_pct: Optional[float] = None

    if df is not None and not df.empty and date_cols and date_cols[0] in df.columns and sales_col and sales_col in df.columns:
        try:
            dt = pd.to_datetime(df[date_cols[0]], errors="coerce", format="mixed")
            w = pd.DataFrame({"dt": dt, "val": pd.to_numeric(df[sales_col], errors="coerce")}).dropna()
            if not w.empty:
                w["period"] = w["dt"].dt.to_period("M").astype(str)
                monthly = w.groupby("period")["val"].sum().sort_index()
                if len(monthly) >= 1:
                    peak_period = str(monthly.idxmax())
                    peak_value = round(float(monthly.max()), 2)
                if len(monthly) >= 2 and float(monthly.iloc[-2]) != 0:
                    trend_pct = round(
                        ((float(monthly.iloc[-1]) - float(monthly.iloc[-2])) / abs(float(monthly.iloc[-2]))) * 100.0,
                        2,
                    )
        except Exception:
            pass

    if sales_kpi:
        top_region_kpi = next((k for k in kpis if k.get("key") == "top_region"), None)
        trending_sale = {
            "label": sales_kpi.get("label", "Total Sales"),
            "metric_column": sales_kpi.get("source_column"),
            "total_value": sales_kpi.get("value"),
            "is_monetary": _is_monetary_col(sales_kpi.get("source_column") or sales_kpi.get("label")),
            "peak_period": peak_period,
            "peak_value": peak_value,
            "trend_pct": trend_pct,
            "top_region": str(top_region_kpi.get("value")) if top_region_kpi else None,
        }
    elif sales_col and df is not None and not df.empty and sales_col in df.columns:
        clean_num = pd.to_numeric(df[sales_col], errors="coerce").dropna()
        if not clean_num.empty:
            trending_sale = {
                "label": f"Total {sales_col}",
                "metric_column": sales_col,
                "total_value": round(float(clean_num.sum()), 2),
                "is_monetary": _is_monetary_col(sales_col),
                "peak_period": peak_period,
                "peak_value": peak_value,
                "trend_pct": trend_pct,
                "top_region": None,
            }

    summary = {
        "dataset_id": dataset.id,
        "dataset_name": ds_name,
        "uploaded_at": dataset.uploaded_at.isoformat() if dataset.uploaded_at else get_utc_now().isoformat(),
        "trending_item": trending_item,
        "trending_sale": trending_sale,
    }

    try:
        serialized = json.dumps(summary)
        if cached_trending:
            cached_trending.result = serialized
            cached_trending.created_at = get_utc_now()
        else:
            db.add(
                Analysis(
                    dataset_id=dataset.id,
                    analysis_type="trending_summary",
                    result=serialized,
                    created_at=get_utc_now(),
                )
            )
        db.commit()
    except Exception:
        db.rollback()

    return summary


def get_trending_notifications_for_user(db: Session, user_id: int, limit: int = 5) -> List[Dict[str, Any]]:
    """
    Generates structured Trending Item & Trending Sale notifications
    across the authenticated user's uploaded datasets.
    """
    datasets = (
        db.query(Dataset)
        .filter(Dataset.user_id == user_id)
        .order_by(Dataset.uploaded_at.desc(), Dataset.id.desc())
        .limit(limit)
        .all()
    )

    notifications: List[Dict[str, Any]] = []
    for ds in datasets:
        summary = _compute_dataset_trending_summary(db=db, dataset=ds, user_id=user_id)
        if not summary:
            continue

        ds_name = summary["dataset_name"]
        created_at = summary["uploaded_at"]

        t_item = summary.get("trending_item")
        if t_item:
            notifications.append(
                {
                    "id": f"trend-item-{ds.id}",
                    "kind": "trending_item",
                    "dataset_id": ds.id,
                    "dataset_name": ds_name,
                    "title": f"Trending Item in {ds_name}",
                    "item_name": t_item["item_name"],
                    "item_column": t_item["item_column"],
                    "metric_column": t_item.get("metric_column"),
                    "metric_value": t_item.get("metric_value"),
                    "is_monetary": bool(t_item.get("is_monetary")),
                    "order_count": t_item.get("order_count"),
                    "share_pct": t_item.get("share_pct"),
                    "created_at": created_at,
                }
            )

        t_sale = summary.get("trending_sale")
        if t_sale:
            notifications.append(
                {
                    "id": f"trend-sale-{ds.id}",
                    "kind": "trending_sale",
                    "dataset_id": ds.id,
                    "dataset_name": ds_name,
                    "title": f"Trending Sales in {ds_name}",
                    "label": t_sale["label"],
                    "metric_column": t_sale.get("metric_column"),
                    "metric_value": t_sale.get("total_value"),
                    "is_monetary": bool(t_sale.get("is_monetary")),
                    "peak_period": t_sale.get("peak_period"),
                    "peak_value": t_sale.get("peak_value"),
                    "trend_pct": t_sale.get("trend_pct"),
                    "top_region": t_sale.get("top_region"),
                    "created_at": created_at,
                }
            )

    return notifications
