import re
from typing import Any, Dict, List, Optional, Tuple
import numpy as np
import pandas as pd

from session import UPLOADS_DIR
from backend_app_models__dataset import Dataset
from assistant_lang_normalizer import (
    normalize_multilingual_query,
    transliterate_indic_tokens,
)
from dataset_service import read_dataset_file

_STOPWORD_VALUES = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "for", "from",
    "get", "give", "has", "have", "how", "i", "in", "is", "it", "me", "more",
    "my", "no", "not", "of", "on", "only", "or", "please", "pls", "show", "tell",
    "that", "the", "this", "to", "us", "was", "what", "when", "where", "which",
    "who", "why", "with", "yes", "you", "your", "all", "any", "each", "per",
    "top", "best", "worst", "low", "lowest", "high", "highest", "max", "min",
    "total", "avg", "average", "mean", "median", "sum", "count", "row", "rows",
    "col", "column", "columns", "data", "dataset", "value", "values", "id",
}

_METRIC_SYNONYMS: List[Tuple[str, List[str]]] = [
    ("revenue", ["revenue", "total_revenue", "net_revenue", "gross_revenue", "rev", "turnover", "income", "sales_amount"]),
    ("sales", ["sales", "total_sales", "sale", "sales_amount", "revenue", "units_sold", "qty_sold", "qty", "quantity"]),
    ("profit", ["profit", "net_profit", "profit_inr", "profit_margin", "margin", "earnings"]),
    ("margin", ["profit_margin", "margin", "profit"]),
    ("cost", ["cost", "cogs", "total_cost", "expense"]),
    ("price", ["price", "unit_price", "rate", "mrp", "discounted_selling_price"]),
    ("amount", ["amount", "sales_amount", "amount_paid", "total_amount", "order_value", "value", "spend"]),
    ("discount", ["discount", "discount_pct", "discount_percent", "store_discount", "disc"]),
    ("quantity", ["quantity", "qty", "qty_sold", "units", "available_quantity", "count"]),
    ("orders", ["orders", "order_count", "number_of_transactions", "number_of_times_ordered", "transactions"]),
]

_GROUP_SYNONYMS: List[Tuple[str, List[str]]] = [
    ("category", ["category", "product_category", "item_category", "sub_category", "product_subcategory", "dept", "department"]),
    ("product", ["product", "product_name", "product_description", "name", "item", "item_name", "product_no", "sku"]),
    ("region", ["region", "area", "zone", "territory", "country", "state", "location"]),
    ("city", ["city", "customer_city", "town"]),
    ("store", ["store", "store_code", "branch"]),
    ("channel", ["channel", "sales_channel", "platform", "source", "medium"]),
    ("segment", ["segment", "product_segment", "customer_segment", "tier", "type", "group"]),
    ("payment", ["payment", "payment_mode", "payment_method", "mode"]),
    ("customer", ["customer", "customer_name", "client"]),
]


def load_dataset_frame(dataset: Optional[Dataset]) -> Optional[pd.DataFrame]:
    """Safely loads the uploaded CSV/XLSX dataset file into a Pandas DataFrame."""
    if dataset is None:
        return None
    try:
        file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)
        if not file_path.exists():
            return None
        df = read_dataset_file(file_path, dataset.file_type)
        if df is None or df.empty:
            return None
        return df
    except Exception:
        return None


def _norm_text(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _find_cols_by_priority(q_norm: str, candidates: List[str], synonym_table: List[Tuple[str, List[str]]]) -> List[str]:
    """Matches columns in strict pattern priority order so e.g. Total Sales beats Quantity."""
    matched: List[str] = []
    col_norms = [(col, _norm_text(col).replace(" ", "_")) for col in candidates]

    for trigger, patterns in synonym_table:
        if re.search(rf"\b{re.escape(trigger)}(?:s|ies)?\b", q_norm):
            for pattern in patterns:
                # 1) Exact normalized match, 2) token match, 3) substring match
                for match_mode in ("exact", "token", "substr"):
                    for col, norm in col_norms:
                        if col in matched:
                            continue
                        tokens = norm.split("_")
                        hit = (
                            (match_mode == "exact" and norm == pattern)
                            or (match_mode == "token" and pattern in tokens)
                            or (match_mode == "substr" and pattern in norm)
                        )
                        if hit:
                            matched.append(col)
    return matched


def _match_columns_from_question(
    q_lower: str,
    analytics: Dict[str, Any],
) -> Tuple[List[str], List[str], List[str]]:
    """Identifies dataset columns explicitly named or semantically referenced in the question."""
    q_norm = f" {_norm_text(q_lower)} "
    numeric_cols: List[str] = analytics.get("numeric_columns", [])
    categorical_cols: List[str] = analytics.get("categorical_columns", [])
    date_cols: List[str] = analytics.get("date_columns", [])

    def _find_exact(candidates: List[str]) -> List[str]:
        matched: List[str] = []
        for col in sorted(candidates, key=len, reverse=True):
            col_norm = _norm_text(col)
            if not col_norm:
                continue
            if f" {col_norm} " in q_norm or col.lower() in q_lower:
                if col not in matched:
                    matched.append(col)
        return matched

    matched_num = _find_exact(numeric_cols)
    matched_cat = _find_exact(categorical_cols)
    matched_date = _find_exact(date_cols)

    # Synonym match with pattern-level priority so e.g. Total Sales precedes Quantity
    if not matched_num:
        matched_num = _find_cols_by_priority(q_norm, numeric_cols, _METRIC_SYNONYMS)

    if not matched_cat:
        matched_cat = _find_cols_by_priority(q_norm, categorical_cols, _GROUP_SYNONYMS)

    return matched_num, matched_cat, matched_date


def _pick_primary_numeric_col(analytics: Dict[str, Any]) -> Optional[str]:
    """Selects the primary business numeric metric column dynamically."""
    kpis = analytics.get("kpis", [])
    for kpi in kpis:
        src = kpi.get("source_column")
        if src and src in analytics.get("numeric_columns", []):
            return src
    numeric_cols = analytics.get("numeric_columns", [])
    id_cols = {c.get("name") for c in analytics.get("columns", []) if c.get("is_id")}
    non_id = [c for c in numeric_cols if c not in id_cols]
    return non_id[0] if non_id else (numeric_cols[0] if numeric_cols else None)


def _pick_primary_categorical_col(analytics: Dict[str, Any]) -> Optional[str]:
    """Selects the primary business categorical column dynamically."""
    id_cols = {c.get("name") for c in analytics.get("columns", []) if c.get("is_id")}
    cat_cols = [c for c in analytics.get("categorical_columns", []) if c not in id_cols]
    for info in analytics.get("categorical_information", []):
        col = info.get("column")
        if col in cat_cols and 2 <= info.get("unique_count", 0) <= 50:
            return col
    return cat_cols[0] if cat_cols else None


def _detect_filter_values(
    q_lower: str,
    df: pd.DataFrame,
    analytics: Dict[str, Any],
    raw_question: str = "",
) -> List[Tuple[str, Any]]:
    """Detects specific categorical values mentioned in the question (e.g., 'South', 'Chennai', 'चेन्नई')."""
    id_cols = {c.get("name") for c in analytics.get("columns", []) if c.get("is_id")}
    cat_cols = [c for c in analytics.get("categorical_columns", []) if c in df.columns and c not in id_cols]
    col_names_lower = {_norm_text(c) for c in df.columns}
    latin_indic_tokens = transliterate_indic_tokens(raw_question)

    candidates: List[Tuple[int, str, Any, str]] = []
    for col in cat_cols:
        series = df[col].dropna()
        if series.empty:
            continue
        nunique = int(series.nunique())
        if nunique == 0 or nunique > 300:
            continue
        for raw_val in series.unique():
            val_str = str(raw_val).strip()
            val_lower = val_str.lower()
            val_norm = _norm_text(val_str)
            if len(val_norm) < 2:
                continue
            if val_norm in _STOPWORD_VALUES or val_norm in col_names_lower:
                continue
            if val_norm.isdigit():
                continue
            candidates.append((len(val_norm), col, raw_val, val_lower))

    # Longest match first avoids partial overlap (e.g. 'Home Office' before 'Home')
    candidates.sort(key=lambda item: item[0], reverse=True)
    matched: List[Tuple[str, Any]] = []
    used_spans: List[str] = []

    for _, col, raw_val, val_lower in candidates:
        if any(val_lower in prev for prev in used_spans):
            continue
        pattern = rf"(?<!\w){re.escape(val_lower)}(?!\w)"
        is_hit = bool(re.search(pattern, q_lower))
        if not is_hit and latin_indic_tokens and len(val_lower) >= 4:
            val_compact = re.sub(r"[^a-z]", "", val_lower)
            if len(val_compact) >= 4:
                is_hit = any(
                    tok == val_compact
                    or (len(tok) >= 4 and (tok in val_compact or val_compact in tok))
                    for tok in latin_indic_tokens
                )
        if is_hit:
            if not any(m_col == col for m_col, _ in matched):
                matched.append((col, raw_val))
                used_spans.append(val_lower)
                if len(matched) >= 2:
                    break

    return matched


def _safe_float(val: Any) -> Optional[float]:
    try:
        if val is None or pd.isna(val):
            return None
        num = float(val)
        return round(num, 2) if np.isfinite(num) else None
    except Exception:
        return None


def _compute_filtered_facts(
    df: pd.DataFrame,
    filter_pairs: List[Tuple[str, Any]],
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    if not filter_pairs:
        return None

    mask = pd.Series(True, index=df.index)
    for col, val in filter_pairs:
        mask = mask & (df[col].astype(str).str.strip().str.lower() == str(val).strip().lower())

    sub = df[mask]
    total_rows = len(df)
    sub_rows = len(sub)

    target_metrics = matched_num[:2] if matched_num else []
    if not target_metrics:
        primary = _pick_primary_numeric_col(analytics)
        if primary:
            target_metrics = [primary]

    metric_summaries: List[Dict[str, Any]] = []
    for col in target_metrics:
        if col not in sub.columns:
            continue
        s = pd.to_numeric(sub[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
        if s.empty:
            continue
        metric_summaries.append(
            {
                "column": col,
                "sum": _safe_float(s.sum()),
                "mean": _safe_float(s.mean()),
                "median": _safe_float(s.median()),
                "min": _safe_float(s.min()),
                "max": _safe_float(s.max()),
                "count": int(len(s)),
            }
        )

    return {
        "filters": [{"column": c, "value": str(v)} for c, v in filter_pairs],
        "row_count": sub_rows,
        "total_rows": total_rows,
        "share_pct": round((sub_rows / total_rows) * 100.0, 2) if total_rows > 0 else 0.0,
        "metrics": metric_summaries,
    }


def _compute_groupby_facts(
    q_lower: str,
    df: pd.DataFrame,
    matched_cat: List[str],
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    has_ranking_cue = any(
        re.search(rf"\b{w}\b", q_lower)
        for w in [
            "top", "highest", "best", "most", "largest", "leading", "maximum", "max",
            "lowest", "worst", "least", "smallest", "bottom", "minimum", "min",
            "compare", "comparison", "breakdown", "distribution", "each", "every",
        ]
    ) or bool(re.search(r"\b(by|per|across|which)\s+[a-z0-9_]+", q_lower))

    if not has_ranking_cue:
        return None

    group_col = matched_cat[0] if matched_cat else None
    is_time_ranking = any(
        re.search(rf"\b{w}\b", q_lower)
        for w in ["month", "monthly", "year", "yearly", "quarter", "quarterly", "week", "daily", "day", "date", "period"]
    )
    if group_col is None and is_time_ranking:
        # Prefer dedicated time columns (e.g. Month Name, Quarter, Year) if present, else let date_trend answer
        time_col = next(
            (
                c
                for c in analytics.get("categorical_columns", [])
                if any(t in _norm_text(c) for t in ["month", "quarter", "year", "day of week", "week"])
            ),
            None,
        )
        if time_col:
            group_col = time_col
        else:
            return None

    if group_col is None:
        # Only fall back to primary categorical column when question implies comparing entities/segments
        entity_clue = any(
            w in q_lower
            for w in ["which", "by ", "per ", "across ", "compare", "breakdown", "performing", "segment", "distribution"]
        ) or bool(re.search(r"\btop\s+\d+\b", q_lower))
        if not entity_clue:
            return None
        group_col = _pick_primary_categorical_col(analytics)

    if not group_col or group_col not in df.columns:
        return None

    metric_col = matched_num[0] if matched_num else _pick_primary_numeric_col(analytics)
    ascending = any(
        re.search(rf"\b{w}\b", q_lower)
        for w in ["lowest", "worst", "least", "smallest", "bottom", "minimum", "min", "underperforming", "lagging"]
    )

    wants_count_only = (
        any(re.search(rf"\b{w}\b", q_lower) for w in ["how many", "count", "frequency", "orders", "records"])
        and not matched_num
    )
    wants_avg = any(re.search(rf"\b{w}\b", q_lower) for w in ["average", "avg", "mean"])

    # Determine limit if user asked e.g. "top 5"
    limit_match = re.search(r"\b(?:top|bottom|first)\s+(\d+)\b", q_lower)
    limit = min(max(int(limit_match.group(1)), 1), 10) if limit_match else 5

    clean_cat = df[group_col].dropna().astype(str).str.strip()
    if clean_cat.empty:
        return None

    if metric_col and metric_col in df.columns and not wants_count_only:
        work = pd.DataFrame(
            {
                "group": df[group_col].astype(str).str.strip(),
                "metric": pd.to_numeric(df[metric_col], errors="coerce"),
            }
        ).dropna(subset=["group", "metric"])
        work = work[work["group"] != ""]
        if work.empty:
            return None

        grouped = work.groupby("group")["metric"].agg(["sum", "mean", "count"]).reset_index()
        sort_col = "mean" if wants_avg else "sum"
        grouped = grouped.sort_values(by=sort_col, ascending=ascending)
        grand_total = float(work["metric"].sum())

        items = []
        for _, row in grouped.head(limit).iterrows():
            val_sum = _safe_float(row["sum"])
            val_mean = _safe_float(row["mean"])
            share = round((float(row["sum"]) / grand_total) * 100.0, 2) if grand_total else 0.0
            items.append(
                {
                    "name": str(row["group"]),
                    "sum": val_sum,
                    "mean": val_mean,
                    "count": int(row["count"]),
                    "share_pct": share,
                }
            )

        return {
            "group_column": group_col,
            "metric_column": metric_col,
            "sort_by": sort_col,
            "direction": "lowest" if ascending else "highest",
            "total_groups": int(len(grouped)),
            "items": items,
        }

    # Frequency/count breakdown when no numeric metric applies
    counts = clean_cat[clean_cat != ""].value_counts()
    if ascending:
        counts = counts.sort_values(ascending=True)
    total_cnt = int(counts.sum())
    items = [
        {
            "name": str(k),
            "sum": None,
            "mean": None,
            "count": int(v),
            "share_pct": round((int(v) / total_cnt) * 100.0, 2) if total_cnt > 0 else 0.0,
        }
        for k, v in counts.head(limit).items()
    ]
    return {
        "group_column": group_col,
        "metric_column": None,
        "sort_by": "count",
        "direction": "lowest" if ascending else "highest",
        "total_groups": int(len(counts)),
        "items": items,
    }


def _compute_date_trend_facts(
    q_lower: str,
    df: pd.DataFrame,
    matched_date: List[str],
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    wants_trend = any(
        w in q_lower
        for w in [
            "trend", "over time", "month", "monthly", "year", "yearly",
            "quarter", "peak", "growth", "forecast", "predict", "future", "outlook",
        ]
    )
    if not wants_trend:
        return None

    date_cols = matched_date or analytics.get("date_columns", [])
    if not date_cols:
        return None
    date_col = date_cols[0]
    if date_col not in df.columns:
        return None

    parsed = pd.to_datetime(df[date_col], errors="coerce", format="mixed")
    metric_col = matched_num[0] if matched_num else _pick_primary_numeric_col(analytics)

    work = pd.DataFrame({"dt": parsed}).dropna(subset=["dt"])
    if work.empty:
        return None

    use_yearly = any(re.search(rf"\b{w}\b", q_lower) for w in ["year", "yearly", "annual"])
    use_quarterly = any(re.search(rf"\b{w}\b", q_lower) for w in ["quarter", "quarterly"])
    freq = "Y" if use_yearly else ("Q" if use_quarterly else "M")

    if metric_col and metric_col in df.columns:
        work["val"] = pd.to_numeric(df.loc[work.index, metric_col], errors="coerce")
        work = work.dropna(subset=["val"])
        if work.empty:
            return None
        work["period"] = work["dt"].dt.to_period(freq).astype(str)
        grouped = work.groupby("period")["val"].sum().sort_index()
    else:
        metric_col = None
        work["period"] = work["dt"].dt.to_period(freq).astype(str)
        grouped = work.groupby("period").size().sort_index()

    if len(grouped) < 2:
        return None

    first_p, first_v = str(grouped.index[0]), _safe_float(grouped.iloc[0])
    last_p, last_v = str(grouped.index[-1]), _safe_float(grouped.iloc[-1])
    peak_p = str(grouped.idxmax())
    peak_v = _safe_float(grouped.max())
    low_p = str(grouped.idxmin())
    low_v = _safe_float(grouped.min())

    pct_change = None
    if first_v is not None and last_v is not None and first_v != 0:
        pct_change = round(((last_v - first_v) / abs(first_v)) * 100.0, 2)

    return {
        "date_column": date_col,
        "metric_column": metric_col,
        "periods_count": int(len(grouped)),
        "first_period": first_p,
        "first_value": first_v,
        "last_period": last_p,
        "last_value": last_v,
        "peak_period": peak_p,
        "peak_value": peak_v,
        "lowest_period": low_p,
        "lowest_value": low_v,
        "pct_change": pct_change,
    }


def _compute_correlation_facts(
    q_lower: str,
    df: pd.DataFrame,
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    if not any(w in q_lower for w in ["correlat", "relationship", "related", "impact", "affect", "dependency"]):
        return None

    id_cols = {c.get("name") for c in analytics.get("columns", []) if c.get("is_id")}
    num_cols = [c for c in analytics.get("numeric_columns", []) if c in df.columns and c not in id_cols]
    if len(num_cols) < 2:
        return None

    cols = matched_num[:2] if len(matched_num) >= 2 else num_cols[:4]
    num_df = df[cols].apply(pd.to_numeric, errors="coerce")
    corr_matrix = num_df.corr()

    pairs: List[Dict[str, Any]] = []
    for i in range(len(cols)):
        for j in range(i + 1, len(cols)):
            val = _safe_float(corr_matrix.iloc[i, j])
            if val is not None:
                pairs.append({"col_a": cols[i], "col_b": cols[j], "r": round(val, 3)})

    if not pairs:
        return None
    pairs.sort(key=lambda p: abs(p["r"]), reverse=True)
    return {"pairs": pairs[:3]}


def _compute_outlier_facts(
    q_lower: str,
    df: pd.DataFrame,
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    if not any(w in q_lower for w in ["outlier", "anomal", "unusual", "spike", "extreme"]):
        return None

    col = matched_num[0] if matched_num else _pick_primary_numeric_col(analytics)
    if not col or col not in df.columns:
        return None

    s = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
    if len(s) < 4:
        return None

    q1 = float(s.quantile(0.25))
    q3 = float(s.quantile(0.75))
    iqr = q3 - q1
    lower = q1 - 1.5 * iqr
    upper = q3 + 1.5 * iqr
    outliers = s[(s < lower) | (s > upper)]

    return {
        "column": col,
        "outlier_count": int(len(outliers)),
        "total_count": int(len(s)),
        "lower_bound": round(lower, 2),
        "upper_bound": round(upper, 2),
        "min_outlier": _safe_float(outliers.min()) if not outliers.empty else None,
        "max_outlier": _safe_float(outliers.max()) if not outliers.empty else None,
    }


def _compute_derived_profit(
    q_lower: str,
    df: pd.DataFrame,
    matched_num: List[str],
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Computes profit & profit margin from Revenue/Sales - Cost/COGS when no explicit profit column exists."""
    if not any(re.search(rf"\b{w}\b", q_lower) for w in ["profit", "margin", "earnings"]):
        return None

    if any("profit" in _norm_text(c) or "margin" in _norm_text(c) for c in matched_num):
        return None

    num_cols = [c for c in analytics.get("numeric_columns", []) if c in df.columns]
    rev_col = next(
        (c for c in num_cols if any(k in _norm_text(c) for k in ["revenue", "sales amount", "total sales", "amount paid", "sales"])),
        None,
    )
    cost_col = next(
        (c for c in num_cols if any(k in _norm_text(c) for k in ["cost", "cogs", "expense"])),
        None,
    )
    if not rev_col or not cost_col:
        return None

    rev_s = pd.to_numeric(df[rev_col], errors="coerce")
    cost_s = pd.to_numeric(df[cost_col], errors="coerce")
    valid = pd.DataFrame({"rev": rev_s, "cost": cost_s}).dropna()
    if valid.empty:
        return None

    profit_s = valid["rev"] - valid["cost"]
    rev_total = float(valid["rev"].sum())
    cost_total = float(valid["cost"].sum())
    profit_total = float(profit_s.sum())
    margin_pct = round((profit_total / rev_total) * 100.0, 2) if rev_total else 0.0

    return {
        "revenue_column": rev_col,
        "cost_column": cost_col,
        "total_revenue": _safe_float(rev_total),
        "total_cost": _safe_float(cost_total),
        "total_profit": _safe_float(profit_total),
        "avg_profit": _safe_float(profit_s.mean()),
        "profit_margin_pct": margin_pct,
    }


def _compute_order_count_facts(
    q_lower: str,
    df: pd.DataFrame,
    analytics: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Computes exact order/transaction count when the user asks how many orders/transactions exist."""
    wants_orders = any(
        re.search(rf"\b{p}\b", q_lower)
        for p in ["orders", "order", "transactions", "transaction"]
    )
    wants_how_many = any(
        p in q_lower
        for p in ["how many", "total order", "number of order", "count", "total transaction", "number of transaction"]
    )
    if not (wants_orders and wants_how_many):
        return None

    for col in df.columns:
        norm = _norm_text(col).replace(" ", "_")
        if norm in ("number_of_transactions", "orders", "order_count", "transactions"):
            s = pd.to_numeric(df[col], errors="coerce").dropna()
            if not s.empty:
                return {"source": col, "count": int(round(float(s.sum()))), "unique_orders": None}

    for col in df.columns:
        norm = _norm_text(col).replace(" ", "_")
        if "order_id" in norm or "invoice" in norm or "transaction_id" in norm:
            uniq = int(df[col].dropna().nunique())
            return {"source": col, "count": int(len(df)), "unique_orders": uniq}

    return {"source": "rows", "count": int(len(df)), "unique_orders": None}


def compute_query_facts(
    question: str,
    df: Optional[pd.DataFrame],
    analytics: Dict[str, Any],
) -> Dict[str, Any]:
    """Computes targeted real-data answers directly from the dataset across all supported languages."""
    q_semantic = normalize_multilingual_query(question)
    matched_num, matched_cat, matched_date = _match_columns_from_question(q_semantic, analytics)

    facts: Dict[str, Any] = {
        "matched_numeric_cols": matched_num,
        "matched_categorical_cols": matched_cat,
        "matched_date_cols": matched_date,
        "filtered": None,
        "groupby": None,
        "date_trend": None,
        "correlation": None,
        "outliers": None,
        "derived_profit": None,
        "order_count": None,
        "column_totals": {},
    }

    if df is not None and not df.empty:
        for col in matched_num[:3]:
            if col in df.columns:
                s = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan).dropna()
                if not s.empty:
                    facts["column_totals"][col] = _safe_float(s.sum())
        filter_pairs = _detect_filter_values(q_semantic, df, analytics, raw_question=question)
        facts["filtered"] = _compute_filtered_facts(df, filter_pairs, matched_num, analytics)
        facts["groupby"] = _compute_groupby_facts(q_semantic, df, matched_cat, matched_num, analytics)
        facts["date_trend"] = _compute_date_trend_facts(q_semantic, df, matched_date, matched_num, analytics)
        facts["correlation"] = _compute_correlation_facts(q_semantic, df, matched_num, analytics)
        facts["outliers"] = _compute_outlier_facts(q_semantic, df, matched_num, analytics)
        facts["derived_profit"] = _compute_derived_profit(q_semantic, df, matched_num, analytics)
        facts["order_count"] = _compute_order_count_facts(q_semantic, df, analytics)

    return facts
