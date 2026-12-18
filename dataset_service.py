import os
import re
import uuid
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np
import pandas as pd
from fastapi import UploadFile, HTTPException, status
from sqlalchemy.orm import Session

from session import UPLOADS_DIR
from backend_app_models__dataset import Dataset
from user import User
from backend_app_schemas__dataset import ColumnDetail, DatasetPreviewResponse

MAX_FILE_SIZE_BYTES = 1024 * 1024 * 1024 * 1024  # 1 Terabyte
ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def sanitize_filename(filename: str) -> str:
    """Removes path traversal components and unsafe characters from filenames."""
    clean_name = os.path.basename(filename)
    clean_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", clean_name)
    return clean_name or "dataset"


def map_pandas_dtype_to_friendly_name(dtype: Any) -> str:
    """Converts raw Pandas/NumPy dtype string into a clean business-friendly label."""
    dtype_str = str(dtype).lower()
    if "int" in dtype_str:
        return "Integer"
    elif "float" in dtype_str:
        return "Float"
    elif "datetime" in dtype_str:
        return "DateTime"
    elif "bool" in dtype_str:
        return "Boolean"
    elif "category" in dtype_str:
        return "Category"
    else:
        return "Text"


def read_dataset_file(file_path: Path, file_type: str) -> pd.DataFrame:
    """
    Safely reads a CSV or Excel file into a Pandas DataFrame.
    Includes encoding fallbacks and robust error handling.
    """
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The requested dataset file is missing from the server storage."
        )

    try:
        if file_type == "csv":
            try:
                df = pd.read_csv(file_path, encoding="utf-8")
            except UnicodeDecodeError:
                df = pd.read_csv(file_path, encoding="latin1")
        elif file_type in ("xlsx", "xls"):
            df = pd.read_excel(file_path, engine="openpyxl")
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported file format '{file_type}'. Supported formats are CSV and Excel (.xlsx, .xls)."
            )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unable to parse dataset. File may be corrupted or incorrectly formatted."
        )

    return df


def save_and_process_upload(
    file: UploadFile,
    current_user: User,
    db: Session
) -> Dataset:
    """
    Validates, saves to disk, profiles with Pandas, and stores metadata in SQLite.
    """
    raw_filename = file.filename or "uploaded_data.csv"
    ext = Path(raw_filename).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file extension '{ext}'. Only CSV (.csv) and Excel (.xlsx, .xls) files are supported."
        )

    # Clean the filename and create a collision-proof UUID storage filename
    safe_original = sanitize_filename(raw_filename)
    file_type = "csv" if ext == ".csv" else "xlsx"
    stored_name = f"{uuid.uuid4().hex}_{safe_original}"
    stored_path = UPLOADS_DIR / stored_name

    # Read binary contents and validate size
    try:
        contents = file.file.read()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Failed to read the uploaded file contents."
        )

    file_size = len(contents)
    if file_size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty (0 bytes). Please upload a valid dataset."
        )

    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File size exceeds the 1TB maximum limit. (Uploaded: {file_size / (1024 * 1024 * 1024 * 1024):.2f}TB)"
        )

    # Save to disk
    try:
        with open(stored_path, "wb") as f:
            f.write(contents)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to save dataset file to disk."
        )

    # Parse with Pandas to extract row and column dimensions
    try:
        df = read_dataset_file(stored_path, file_type)
    except HTTPException:
        # Clean up file on disk if parsing fails
        if stored_path.exists():
            stored_path.unlink()
        raise

    row_count = int(len(df))
    column_count = int(len(df.columns))

    if column_count == 0 or row_count == 0:
        if stored_path.exists():
            stored_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded dataset contains 0 rows or 0 columns."
        )

    # Create Database Entity
    dataset = Dataset(
        user_id=current_user.id,
        filename=safe_original,
        original_filename=safe_original,
        stored_filename=stored_name,
        storage_path=str(stored_path.relative_to(UPLOADS_DIR.parent)),
        file_size=file_size,
        file_type=file_type,
        row_count=row_count,
        column_count=column_count,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)

    return dataset


def get_user_datasets(db: Session, user_id: int) -> List[Dataset]:
    """Retrieves all datasets uploaded by the current authenticated user."""
    return db.query(Dataset).filter(Dataset.user_id == user_id).order_by(Dataset.uploaded_at.desc()).all()


def get_dataset_by_id(db: Session, dataset_id: int, user_id: int) -> Dataset:
    """
    Retrieves a dataset ensuring user isolation.
    Raises 404 if not found or if the dataset belongs to a different user.
    """
    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id,
        Dataset.user_id == user_id
    ).first()

    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dataset not found or you do not have permission to access it."
        )

    return dataset


def get_dataset_preview(db: Session, dataset_id: int, user_id: int) -> DatasetPreviewResponse:
    """
    Loads dataset, calculates missing values, duplicates, and returns first 10 rows.
    """
    dataset = get_dataset_by_id(db, dataset_id, user_id)
    file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)

    df = read_dataset_file(file_path, dataset.file_type)

    columns = [str(c) for c in df.columns]
    data_types = {str(c): map_pandas_dtype_to_friendly_name(df[c].dtype) for c in df.columns}
    missing_summary = {str(c): int(df[c].isna().sum()) for c in df.columns}
    total_missing = sum(missing_summary.values())
    duplicates_count = int(df.duplicated().sum())

    total_rows = len(df)
    column_details = [
        ColumnDetail(
            name=str(col),
            data_type=data_types[str(col)],
            missing_count=missing_summary[str(col)],
            missing_percentage=round((missing_summary[str(col)] / total_rows * 100), 1) if total_rows > 0 else 0.0
        )
        for col in df.columns
    ]

    # Clean first 10 rows for JSON serialization (replace NaN/inf with None)
    head_df = df.head(10).copy()
    head_df = head_df.replace([np.inf, -np.inf], None)
    head_df = head_df.where(pd.notnull(head_df), None)
    first_10_rows = head_df.to_dict(orient="records")

    return DatasetPreviewResponse(
        dataset_id=dataset.id,
        filename=dataset.original_filename or dataset.filename,
        file_type=dataset.file_type,
        file_size=dataset.file_size,
        row_count=int(len(df)),
        column_count=int(len(df.columns)),
        uploaded_at=dataset.uploaded_at,
        columns=columns,
        data_types=data_types,
        column_details=column_details,
        missing_values_summary=missing_summary,
        total_missing_values=total_missing,
        duplicate_rows_count=duplicates_count,
        first_10_rows=first_10_rows,
    )


def get_dataset_rows(
    db: Session,
    dataset_id: int,
    user_id: int,
    page: int = 1,
    page_size: int = 50,
    search: str = "",
) -> Dict[str, Any]:
    """
    Loads the uploaded dataset and returns paginated, searchable rows
    so the user can inspect the complete dataset. Enforces user isolation.
    """
    dataset = get_dataset_by_id(db, dataset_id, user_id)
    file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)
    df = read_dataset_file(file_path, dataset.file_type)

    total_rows = int(len(df))
    columns = [str(c) for c in df.columns]
    data_types = {str(c): map_pandas_dtype_to_friendly_name(df[c].dtype) for c in df.columns}

    if search and search.strip():
        q = search.strip().lower()
        mask = df.apply(
            lambda row: row.astype(str).str.lower().str.contains(q, regex=False).any(),
            axis=1,
        )
        filtered_df = df[mask]
    else:
        filtered_df = df

    filtered_rows = int(len(filtered_df))
    safe_page_size = max(1, min(200, int(page_size)))
    total_pages = max(1, (filtered_rows + safe_page_size - 1) // safe_page_size)
    safe_page = max(1, min(int(page), total_pages))

    start = (safe_page - 1) * safe_page_size
    end = start + safe_page_size
    slice_df = filtered_df.iloc[start:end].copy()
    slice_df = slice_df.replace([np.inf, -np.inf], None)
    slice_df = slice_df.where(pd.notnull(slice_df), None)

    return {
        "dataset_id": dataset.id,
        "filename": dataset.original_filename or dataset.filename,
        "file_type": dataset.file_type,
        "total_rows": total_rows,
        "filtered_rows": filtered_rows,
        "column_count": int(len(df.columns)),
        "columns": columns,
        "data_types": data_types,
        "page": safe_page,
        "page_size": safe_page_size,
        "total_pages": total_pages,
        "start_index": start + 1 if filtered_rows > 0 else 0,
        "rows": slice_df.to_dict(orient="records"),
    }


def delete_dataset(db: Session, dataset_id: int, user_id: int) -> None:
    """
    Deletes the dataset record and removes physical file from disk.
    Enforces user isolation.
    """
    dataset = get_dataset_by_id(db, dataset_id, user_id)
    file_path = UPLOADS_DIR / (dataset.stored_filename or dataset.filename)

    # Remove file on disk if it exists
    if file_path.exists():
        try:
            file_path.unlink()
        except Exception as e:
            print(f"Warning: Could not delete disk file {file_path}: {e}")

    # Remove database record (cascades to child records)
    db.delete(dataset)
    db.commit()
