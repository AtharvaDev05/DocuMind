from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
import shutil
import uuid
import os

import fitz
from app.utils.pdf_reader import extract_pages_from_pdf
from app.utils.text_splitter import split_pdf_pages, deduplicate_chunks
from app.services.embedding import create_embeddings
from app.services.vector_store import store_embeddings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.db_models import User, Document
from app.models.request_models import DocumentResponse

router = APIRouter()

@router.get("/")
def upload_page():
    return {
        "message": "Upload route is working!"
    }

@router.post("/", response_model=DocumentResponse)
def upload_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if file.content_type != "application/pdf" and not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed."
        )

    os.makedirs("uploads", exist_ok=True)

    document_id = str(uuid.uuid4())
    clean_filename = os.path.basename(file.filename)
    unique_filename = f"{document_id}_{clean_filename}"
    file_path = os.path.join("uploads", unique_filename)

    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        file_size = os.path.getsize(file_path)
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to save file: {str(e)}"
        )

    try:
        # 1. Page-aware extraction
        pages = extract_pages_from_pdf(file_path)
        page_count = len(fitz.open(file_path))

        # 2. Adaptive chunking per page
        chunks = split_pdf_pages(pages, chunk_size=800, chunk_overlap=150)

        # 3. Duplicate optimization
        unique_chunks = deduplicate_chunks(chunks)

        # 4. Generate embeddings and store with page metadata
        if unique_chunks:
            chunk_texts = [c["text"] for c in unique_chunks]
            embeddings = create_embeddings(chunk_texts)
            store_embeddings(
                chunks=unique_chunks,
                embeddings=embeddings,
                document_id=document_id,
                filename=clean_filename,
                user_id=current_user.id
            )
        
        # 5. Persist Document in PostgreSQL
        new_doc = Document(
            id=document_id,
            user_id=current_user.id,
            filename=clean_filename,
            stored_filename=unique_filename,
            file_size=file_size,
            mime_type=file.content_type or "application/pdf",
            page_count=page_count,
            processing_status="ready"
        )
        db.add(new_doc)
        db.commit()
        db.refresh(new_doc)

        return new_doc

    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(
            status_code=500,
            detail=f"Error processing PDF: {str(e)}"
        )
