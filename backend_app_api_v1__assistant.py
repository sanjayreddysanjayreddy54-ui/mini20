from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from session import get_db
from user import User
from backend_app_schemas__assistant import (
    AssistantAskRequest,
    AssistantAskResponse,
    AssistantHistoryItem,
    AssistantTTSRequest,
    SearchHistorySaveRequest,
)
from assistant_service import (
    ask_dataset_question,
    clear_user_assistant_history,
    delete_assistant_history_item,
    get_assistant_status,
    get_user_assistant_history,
    save_dataset_search_history,
    synthesize_speech_audio,
)
from auth_service import get_current_user

router = APIRouter()


@router.get(
    "/status",
    status_code=status.HTTP_200_OK,
    summary="Check whether Google Gemini API key is configured",
)
def assistant_status(current_user: User = Depends(get_current_user)):
    return get_assistant_status()


@router.get(
    "/history",
    response_model=List[AssistantHistoryItem],
    status_code=status.HTTP_200_OK,
    summary="List saved search & AI question history for the authenticated user",
)
def list_history(
    dataset_id: Optional[int] = Query(None, description="Optional dataset ID filter"),
    search: str = Query("", description="Optional text filter across saved queries"),
    limit: int = Query(100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_assistant_history(
        db=db,
        user_id=current_user.id,
        dataset_id=dataset_id,
        search=search,
        limit=limit,
    )


@router.post(
    "/history/search",
    response_model=AssistantHistoryItem,
    status_code=status.HTTP_201_CREATED,
    summary="Save a dataset table search query to user history",
)
def save_search_history(
    payload: SearchHistorySaveRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return save_dataset_search_history(
        db=db,
        user_id=current_user.id,
        dataset_id=payload.dataset_id,
        query_text=payload.query,
        matched_rows=payload.matched_rows,
    )


@router.delete(
    "/history/{history_id}",
    status_code=status.HTTP_200_OK,
    summary="Delete a saved history item",
)
def remove_history_item(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return delete_assistant_history_item(
        db=db,
        user_id=current_user.id,
        history_id=history_id,
    )


@router.delete(
    "/history",
    status_code=status.HTTP_200_OK,
    summary="Clear saved history for the authenticated user",
)
def clear_history(
    dataset_id: Optional[int] = Query(None, description="Optional dataset ID filter"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return clear_user_assistant_history(
        db=db,
        user_id=current_user.id,
        dataset_id=dataset_id,
    )


@router.get(
    "/{dataset_id}/history",
    response_model=List[AssistantHistoryItem],
    status_code=status.HTTP_200_OK,
    summary="List saved AI history for a specific dataset",
)
def list_dataset_history(
    dataset_id: int,
    search: str = Query("", description="Optional search query"),
    limit: int = Query(100, ge=1, le=300),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return get_user_assistant_history(
        db=db,
        user_id=current_user.id,
        dataset_id=dataset_id,
        search=search,
        limit=limit,
    )


@router.post(
    "/{dataset_id}/ask",
    response_model=AssistantAskResponse,
    status_code=status.HTTP_200_OK,
    summary="Ask a natural-language question about an uploaded dataset",
)
def ask_assistant(
    dataset_id: int,
    payload: AssistantAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Answers a natural-language question for the authenticated user's dataset
    using the existing dataset and analytics services.
    """
    return ask_dataset_question(
        db=db,
        dataset_id=dataset_id,
        user_id=current_user.id,
        question=payload.question,
        language=payload.language,
        currency=payload.currency,
    )


@router.post(
    "/tts",
    status_code=status.HTTP_200_OK,
    summary="Synthesize speech MP3 audio for AI assistant replies in any supported language",
)
def text_to_speech(
    payload: AssistantTTSRequest,
    current_user: User = Depends(get_current_user),
):
    audio_bytes = synthesize_speech_audio(text=payload.text, language=payload.language)
    return Response(content=audio_bytes, media_type="audio/mpeg")
