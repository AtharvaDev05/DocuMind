from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import List
import uuid

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import User, Conversation, Message, Document
from app.models.request_models import (
    ConversationCreateRequest,
    ConversationUpdateRequest,
    ConversationSummaryResponse,
    ConversationDetailResponse,
    MessageCreateRequest,
    MessageResponse
)

router = APIRouter(prefix="/conversations", tags=["Conversations"])

@router.get("/", response_model=List[ConversationSummaryResponse])
def list_conversations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    List all conversations for the authenticated user, ordered by most recently updated.
    """
    conversations = (
        db.query(Conversation)
        .filter(Conversation.user_id == current_user.id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )

    summaries = []
    for conv in conversations:
        # Get count of messages and the latest message snippet
        msg_count = db.query(func.count(Message.id)).filter(Message.conversation_id == conv.id).scalar() or 0
        last_msg = (
            db.query(Message.content)
            .filter(Message.conversation_id == conv.id)
            .order_by(Message.created_at.desc())
            .first()
        )
        last_msg_snippet = last_msg[0][:80] if last_msg else None
        doc_name = conv.document.filename if conv.document else None

        summaries.append(
            ConversationSummaryResponse(
                id=conv.id,
                title=conv.title,
                document_id=conv.document_id,
                document_name=doc_name,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                message_count=msg_count,
                last_message=last_msg_snippet
            )
        )

    return summaries

@router.post("/", response_model=ConversationDetailResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    req: ConversationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Create a new conversation, optionally scoped to a document.
    """
    # Verify document ownership if document_id is passed
    doc = None
    if req.document_id:
        doc = (
            db.query(Document)
            .filter(Document.id == req.document_id, Document.user_id == current_user.id)
            .first()
        )
        if not doc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Specified document not found."
            )

    conv_id = str(uuid.uuid4())
    default_title = req.title.strip() if req.title and req.title.strip() else (
        f"Chat with {doc.filename}" if doc else "New Conversation"
    )

    new_conv = Conversation(
        id=conv_id,
        user_id=current_user.id,
        document_id=req.document_id,
        title=default_title
    )
    db.add(new_conv)
    db.commit()
    db.refresh(new_conv)

    return new_conv

@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Get full conversation details including all messages in order.
    """
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found."
        )

    return conv

@router.patch("/{conversation_id}", response_model=ConversationDetailResponse)
def update_conversation(
    conversation_id: str,
    req: ConversationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Rename conversation or update scoped document.
    """
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found."
        )

    if req.title is not None:
        title = req.title.strip()
        if not title:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Title cannot be empty."
            )
        conv.title = title

    if req.document_id is not None:
        if req.document_id == "":
            conv.document_id = None
        else:
            doc = (
                db.query(Document)
                .filter(Document.id == req.document_id, Document.user_id == current_user.id)
                .first()
            )
            if not doc:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Specified document not found."
                )
            conv.document_id = doc.id

    db.commit()
    db.refresh(conv)
    return conv

@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Delete a conversation and all its messages.
    """
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found."
        )

    db.delete(conv)
    db.commit()

    return {
        "message": "Conversation deleted successfully",
        "conversation_id": conversation_id
    }

@router.post("/{conversation_id}/messages", response_model=MessageResponse)
def add_message_to_conversation(
    conversation_id: str,
    req: MessageCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Append a message directly to a conversation.
    """
    conv = (
        db.query(Conversation)
        .filter(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
        .first()
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found."
        )

    message = Message(
        conversation_id=conversation_id,
        role=req.role,
        content=req.content,
        sources=req.sources
    )
    db.add(message)
    # Touch conversation updated_at
    conv.updated_at = func.now()
    db.commit()
    db.refresh(message)

    return message

