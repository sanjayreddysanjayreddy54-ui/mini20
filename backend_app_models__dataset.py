from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from session import Base


def get_utc_now():
    return datetime.now(timezone.utc)


class Dataset(Base):
    """Dataset database model representing an uploaded business file."""
    __tablename__ = "datasets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)  # Display name / original filename
    original_filename = Column(String(255), nullable=True)
    stored_filename = Column(String(255), nullable=True)
    storage_path = Column(String(500), nullable=True)
    file_size = Column(Integer, default=0, nullable=False)  # in bytes
    file_type = Column(String(50), nullable=False)  # 'csv', 'xlsx', 'xls'
    row_count = Column(Integer, default=0, nullable=False)
    column_count = Column(Integer, default=0, nullable=False)
    uploaded_at = Column(DateTime, default=get_utc_now, nullable=False)

    # Relationships
    user = relationship("User", back_populates="datasets")
    chat_history = relationship("ChatHistory", back_populates="dataset", cascade="all, delete-orphan")
    insights = relationship("Insight", back_populates="dataset", cascade="all, delete-orphan")
    analyses = relationship("Analysis", back_populates="dataset", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="dataset", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Dataset id={self.id} filename='{self.filename}' rows={self.row_count}>"
