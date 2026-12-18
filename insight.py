from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from session import Base


def get_utc_now():
    return datetime.now(timezone.utc)


class Insight(Base):
    """Insight database model storing AI-generated executive findings & recommendations."""
    __tablename__ = "insights"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    dataset_id = Column(Integer, ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(50), default="info", nullable=False)  # info, warning, critical, success
    recommendation = Column(Text, nullable=True)
    created_at = Column(DateTime, default=get_utc_now, nullable=False)

    # Relationships
    dataset = relationship("Dataset", back_populates="insights")

    def __repr__(self) -> str:
        return f"<Insight id={self.id} title='{self.title}'>"
