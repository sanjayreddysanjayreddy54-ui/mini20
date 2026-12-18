from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class AssistantAskRequest(BaseModel):
    """Natural-language question request for a dataset."""
    question: str = Field(..., min_length=1, max_length=1000, description="Natural-language question about the dataset.")
    language: str = Field(default="en", max_length=10, description="Preferred response language code (en, hi, kn, ta, te, mr).")
    currency: str = Field(default="USD", max_length=10, description="Display currency for monetary metrics (USD or INR).")


class AssistantAskResponse(BaseModel):
    """Structured response from the dataset AI assistant."""
    dataset_id: int
    question: str
    answer: str
    provider: str = "rule_based"
    history_id: Optional[int] = None


class AssistantTTSRequest(BaseModel):
    """Text-to-speech synthesis request for chat responses."""
    text: str = Field(..., min_length=1, max_length=5000)
    language: str = Field(default="en", max_length=10)


class AssistantHistoryItem(BaseModel):
    """Serialized saved AI/search history item."""
    id: int
    dataset_id: int
    dataset_name: str
    question: str
    answer: str
    entry_type: str = "assistant"
    created_at: datetime


class SearchHistorySaveRequest(BaseModel):
    """Saves a dataset row search query into user history."""
    dataset_id: int
    query: str = Field(..., min_length=1, max_length=500)
    matched_rows: int = Field(default=0, ge=0)
