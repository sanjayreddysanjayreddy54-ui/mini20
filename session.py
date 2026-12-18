import os
from pathlib import Path
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

# Define project base directory and ensure writable data directories exist
# (On read-only serverless environments like Vercel, fall back to /tmp/genbi_data)
PROJECT_ROOT = Path(__file__).resolve().parent
if os.getenv("VERCEL"):
    DATA_DIR = Path("/tmp/genbi_data")
else:
    DATA_DIR = PROJECT_ROOT / "data"

DATA_DIR.mkdir(parents=True, exist_ok=True)

UPLOADS_DIR = DATA_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

DEFAULT_DB_PATH = DATA_DIR / "genbi.db"
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH.as_posix()}")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Creates all database tables and ensures schema migrations are applied."""
    from backend_app_models____init__ import (
        User,
        Dataset,
        ChatHistory,
        Insight,
        Analysis,
        Report,
        PasswordResetOTP,
    )
    Base.metadata.create_all(bind=engine)

    # Safe SQLite column migration for existing databases
    if DATABASE_URL.startswith("sqlite"):
        try:
            with engine.connect() as conn:
                raw_conn = conn.connection
                cursor = raw_conn.cursor()
                cursor.execute("PRAGMA table_info(datasets)")
                existing_cols = {row[1] for row in cursor.fetchall()}

                if "original_filename" not in existing_cols:
                    cursor.execute("ALTER TABLE datasets ADD COLUMN original_filename VARCHAR(255)")
                if "stored_filename" not in existing_cols:
                    cursor.execute("ALTER TABLE datasets ADD COLUMN stored_filename VARCHAR(255)")
                if "storage_path" not in existing_cols:
                    cursor.execute("ALTER TABLE datasets ADD COLUMN storage_path VARCHAR(500)")
                if "file_size" not in existing_cols:
                    cursor.execute("ALTER TABLE datasets ADD COLUMN file_size INTEGER DEFAULT 0")

                raw_conn.commit()
        except Exception as e:
            print(f"Database migration notice: {e}")
