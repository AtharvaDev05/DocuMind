from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
import uuid
import json
from typing import List, Dict, Any, Optional

from app.models.request_models import QueryRequest, QueryResponse
from app.services.hybrid_search import perform_hybrid_search
from app.services.reranker import rerank_passages
from app.services.llm import generate_answer, generate_answer_stream
from app.core.database import get_db, SessionLocal
from app.core.security import get_current_user
from app.models.db_models import User, Conversation, Message, Document

router = APIRouter()

def prepare_query_context(request: QueryRequest, current_user: User, db: Session):
    target_docs = request.document_ids or ([request.document_id] if request.document_id else None)
    prior_messages = []

    # 1. Retrieve or auto-create Conversation
    if request.conversation_id:
        conversation = (
            db.query(Conversation)
            .filter(
                Conversation.id == request.conversation_id,
                Conversation.user_id == current_user.id
            )
            .first()
        )
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found."
            )
        
        if not target_docs and conversation.document_id:
            target_docs = [conversation.document_id]

        history_query = (
            db.query(Message.role, Message.content)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc())
            .limit(6)
            .all()
        )
        prior_messages = [
            {"role": row[0], "content": row[1]}
            for row in reversed(history_query)
        ]

        user_msg = Message(
            conversation_id=conversation.id,
            role="user",
            content=request.question
        )
        db.add(user_msg)

        if conversation.title in ["New Conversation", "New Chat"] or conversation.title.startswith("Chat with "):
            title_text = request.question.strip()
            if title_text:
                conversation.title = (title_text[:45] + "...") if len(title_text) > 45 else title_text

        conversation.updated_at = func.now()
        db.commit()

    else:
        auto_title = request.question.strip()
        auto_title = (auto_title[:45] + "...") if len(auto_title) > 45 else auto_title
        conversation = Conversation(
            id=str(uuid.uuid4()),
            user_id=current_user.id,
            document_id=target_docs[0] if target_docs and len(target_docs) == 1 else None,
            title=auto_title or "New Conversation"
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)

        user_msg = Message(
            conversation_id=conversation.id,
            role="user",
            content=request.question
        )
        db.add(user_msg)
        db.commit()

    # 2. Hybrid Search
    scope_param = target_docs if (target_docs and len(target_docs) > 1) else (target_docs[0] if target_docs else None)
    hybrid_candidates = perform_hybrid_search(
        query=request.question,
        user_id=current_user.id,
        document_id=scope_param,
        candidate_k=20
    )

    if not hybrid_candidates:
        return conversation, prior_messages, "", []

    # 3. Cross-Encoder Reranking
    reranked_chunks = rerank_passages(
        query=request.question,
        candidates=hybrid_candidates,
        top_n=5
    )

    # 4. Context assembly and structured citations
    context = ""
    structured_sources = []

    for index, cand in enumerate(reranked_chunks, start=1):
        filename = cand.get("filename", "Document.pdf")
        page_num = cand.get("page_number", 1)
        text = cand.get("text", "").strip()

        context += f"===== SOURCE {index}: [{filename} - Page {page_num}] =====\n"
        context += text
        context += "\n\n"

        score_val = cand.get("rerank_score") or cand.get("rrf_score") or 0.0
        structured_sources.append({
            "document_id": cand.get("document_id"),
            "filename": filename,
            "page_number": int(page_num),
            "excerpt": text[:350],
            "score": round(float(score_val), 4)
        })

    return conversation, prior_messages, context, structured_sources

@router.post("/", response_model=QueryResponse)
def query_documents(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    conversation, prior_messages, context, structured_sources = prepare_query_context(request, current_user, db)

    if not context:
        no_info_answer = "I couldn't find any relevant information in the uploaded documents."
        assistant_msg = Message(
            conversation_id=conversation.id,
            role="assistant",
            content=no_info_answer,
            sources=[]
        )
        db.add(assistant_msg)
        conversation.updated_at = func.now()
        db.commit()
        db.refresh(assistant_msg)

        return QueryResponse(
            answer=no_info_answer,
            sources=[],
            conversation_id=conversation.id,
            message_id=assistant_msg.id
        )

    try:
        answer = generate_answer(
            context=context,
            question=request.question,
            chat_history=prior_messages
        )
    except Exception as e:
        print(f"Error during answer generation: {e}")
        error_answer = "Sorry, something went wrong while generating the answer."
        return QueryResponse(
            answer=error_answer,
            sources=[],
            conversation_id=conversation.id
        )

    assistant_msg = Message(
        conversation_id=conversation.id,
        role="assistant",
        content=answer,
        sources=structured_sources
    )
    db.add(assistant_msg)
    conversation.updated_at = func.now()
    db.commit()
    db.refresh(assistant_msg)

    return QueryResponse(
        answer=answer,
        sources=structured_sources,
        conversation_id=conversation.id,
        message_id=assistant_msg.id
    )

@router.post("/stream")
def query_documents_stream(
    request: QueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Server-Sent Events (SSE) streaming endpoint for typewriter-effect real-time token rendering.
    """
    conversation, prior_messages, context, structured_sources = prepare_query_context(request, current_user, db)
    conv_id = conversation.id

    def stream_generator():
        # First event: Metadata (citations and conversation ID)
        yield f"data: {json.dumps({'type': 'metadata', 'sources': structured_sources, 'conversation_id': conv_id})}\n\n"

        if not context:
            no_info_text = "I couldn't find any relevant information in the uploaded documents."
            yield f"data: {json.dumps({'type': 'token', 'text': no_info_text})}\n\n"
            
            # Persist assistant turn
            local_db = SessionLocal()
            try:
                msg = Message(conversation_id=conv_id, role="assistant", content=no_info_text, sources=[])
                local_db.add(msg)
                local_db.commit()
                yield f"data: {json.dumps({'type': 'done', 'message_id': msg.id})}\n\n"
            finally:
                local_db.close()
            return

        accumulated_text = ""
        try:
            for token in generate_answer_stream(context, request.question, prior_messages):
                accumulated_text += token
                yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"

            # Persist completed assistant response
            local_db = SessionLocal()
            try:
                assistant_msg = Message(
                    conversation_id=conv_id,
                    role="assistant",
                    content=accumulated_text,
                    sources=structured_sources
                )
                local_db.add(assistant_msg)
                # Touch conversation
                conv = local_db.query(Conversation).filter(Conversation.id == conv_id).first()
                if conv:
                    conv.updated_at = func.now()
                local_db.commit()
                local_db.refresh(assistant_msg)
                yield f"data: {json.dumps({'type': 'done', 'message_id': assistant_msg.id})}\n\n"
            finally:
                local_db.close()

        except Exception as e:
            print(f"[Streaming Error] {e}")
            err_msg = f"\n\n⚠️ Error during generation: {str(e)}"
            yield f"data: {json.dumps({'type': 'token', 'text': err_msg})}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'message_id': None})}\n\n"

    return StreamingResponse(
        stream_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )
