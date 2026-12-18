from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from session import Base


def get_utc_now():
    return datetime.now(timezone.utc)


class Analysis(Base):
    """Analysis database model caching statistical profiling, KPIs, and chart configs."""
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    analysis_type = Column(String(100), nullable=False)  # e.g., 'kpis', 'quality', 'charts', 'correlation'
    result = Column(Text, nullable=False)  # JSON-serialized payload
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="analyses")

    def __repr__(self) -> str:
        return f"<Analysis id={self.id} dataset_id={self.dataset_id} type='{self.analysis_type}'>"
