from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import os
import shutil
import fitz

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import User, Document, Conversation, Message
from app.models.request_models import DocumentResponse, DocumentRenameRequest
from app.utils.pdf_reader import extract_pages_from_pdf
from app.utils.text_splitter import split_pdf_pages, deduplicate_chunks
from app.services.embedding import create_embeddings, create_query_embedding
from app.services.vector_store import store_embeddings, delete_document_embeddings, query_embeddings
from app.services.llm import generate_document_summary, generate_suggested_questions

router = APIRouter(prefix="/documents", tags=["Documents"])

@router.get("/", response_model=List[DocumentResponse])
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    documents = (
        db.query(Document)
        .filter(Document.user_id == current_user.id)
        .order_by(Document.upload_date.desc())
        .all()
    )
    return documents

@router.get("/{document_id}", response_model=DocumentResponse)
def get_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found."
        )
    return document

@router.get("/{document_id}/suggested-questions", response_model=List[str])
def get_suggested_questions(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Analyzes document chunks to recommend exploratory questions.
    """
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Retrieve representative chunks
    dummy_emb = create_query_embedding("overview summary introduction key points")
    results = query_embeddings(dummy_emb, user_id=current_user.id, document_id=document_id, n_results=6)
    docs = results.get("documents", [[]])[0]
    context = "\n\n".join(docs[:4]) if docs else f"Document: {document.filename}"

    questions = generate_suggested_questions(context)
    return questions

@router.post("/{document_id}/summarize")
def summarize_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generates an executive summary of the document.
    """
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    dummy_emb = create_query_embedding("executive summary background introduction conclusion")
    results = query_embeddings(dummy_emb, user_id=current_user.id, document_id=document_id, n_results=8)
    docs = results.get("documents", [[]])[0]
    context = "\n\n".join(docs[:6]) if docs else f"Document: {document.filename}"

    summary = generate_document_summary(context)
    return {
        "document_id": document_id,
        "filename": document.filename,
        "summary": summary
    }

@router.patch("/{document_id}", response_model=DocumentResponse)
def rename_document(
    document_id: str,
    rename_data: DocumentRenameRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    new_name = rename_data.filename.strip()
    if not new_name:
        raise HTTPException(status_code=400, detail="Filename cannot be empty.")
    if not new_name.lower().endswith(".pdf"):
        new_name = f"{new_name}.pdf"

    document.filename = new_name
    db.commit()
    db.refresh(document)
    return document

@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    file_path = os.path.join("uploads", document.stored_filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except Exception as e:
            print(f"[Warning] Failed to delete file {file_path}: {e}")

    delete_document_embeddings(document_id, current_user.id)
    db.delete(document)
    db.commit()

    return {
        "message": "Document and associated embeddings deleted successfully",
        "document_id": document_id
    }

@router.put("/{document_id}/replace", response_model=DocumentResponse)
def replace_document(
    document_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    document = (
        db.query(Document)
        .filter(Document.id == document_id, Document.user_id == current_user.id)
        .first()
    )
    if not document:
        raise HTTPException(status_code=404, detail="Document not found.")

    if file.content_type != "application/pdf" and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are allowed.")

    old_file_path = os.path.join("uploads", document.stored_filename)
    if os.path.exists(old_file_path):
        try:
            os.remove(old_file_path)
        except Exception as e:
            print(f"[Warning] Could not remove old file: {e}")

    delete_document_embeddings(document_id, current_user.id)

    clean_filename = os.path.basename(file.filename)
    unique_filename = f"{document_id}_{clean_filename}"
    new_file_path = os.path.join("uploads", unique_filename)

    with open(new_file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    file_size = os.path.getsize(new_file_path)

    try:
        pages = extract_pages_from_pdf(new_file_path)
        page_count = len(fitz.open(new_file_path))
        chunks = split_pdf_pages(pages, chunk_size=800, chunk_overlap=150)
        unique_chunks = deduplicate_chunks(chunks)

        if unique_chunks:
            chunk_texts = [c["text"] for c in unique_chunks]
            embeddings = create_embeddings(chunk_texts)
            store_embeddings(unique_chunks, embeddings, document_id, clean_filename, current_user.id)

        document.filename = clean_filename
        document.stored_filename = unique_filename
        document.file_size = file_size
        document.page_count = page_count
        document.processing_status = "ready"

        db.commit()
        db.refresh(document)
        return document

    except Exception as e:
        document.processing_status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=f"Failed to re-process replaced PDF: {str(e)}")
