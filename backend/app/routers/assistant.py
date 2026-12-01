from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from ..auth import get_current_user
from ..database import get_db
from ..models import User, ChatMessage
from ..schemas import AssistantChatRequest, AssistantChatResponse
from ..services.assistant_service import process_assistant_message

router = APIRouter(prefix="/assistant", tags=["DHASA AI Assistant"])


@router.post("/chat", response_model=AssistantChatResponse)
def chat_with_nutritionist(
    msg: AssistantChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Multilingual (English, Tamil, Tanglish) RAG-powered DHASA AI nutrition assistant."""
    return process_assistant_message(
        message=msg.message,
        user=current_user,
        db=db,
        session_id=msg.session_id or "default",
        scan_context_id=msg.scan_context_id,
    )


@router.get("/history")
def get_chat_history(
    session_id: Optional[str] = Query("default"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(ChatMessage)
        .filter(ChatMessage.user_id == current_user.id, ChatMessage.session_id == session_id)
        .order_by(ChatMessage.created_at.asc())
        .limit(60)
        .all()
    )
    return [
        {
            "id": r.id,
            "role": r.role,
            "content": r.content,
            "language_detected": r.language_detected,
            "created_at": r.created_at.isoformat() if r.created_at else "",
        }
        for r in rows
    ]


@router.delete("/history")
def clear_chat_history(
    session_id: Optional[str] = Query("default"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    db.query(ChatMessage).filter(
        ChatMessage.user_id == current_user.id, ChatMessage.session_id == session_id
    ).delete()
    db.commit()
    return {"message": "Conversation history cleared."}
