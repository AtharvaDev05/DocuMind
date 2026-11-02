from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List, Union, Dict, Any

class SourceCitation(BaseModel):
    document_id: Optional[str] = None
    filename: Optional[str] = "Document"
    page_number: Optional[int] = 1
    excerpt: str
    score: Optional[float] = None

class QueryRequest(BaseModel):
    question: str
    conversation_id: Optional[str] = None
    document_id: Optional[str] = None
    document_ids: Optional[List[str]] = None

class QueryResponse(BaseModel):
    answer: str
    sources: List[Union[SourceCitation, Dict[str, Any], str]]
    conversation_id: Optional[str] = None
    message_id: Optional[int] = None

class RegisterRequest(BaseModel):
    email: str
    username: str
    password: str

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class DocumentResponse(BaseModel):
    id: str
    filename: str
    stored_filename: str
    file_size: int
    mime_type: str
    page_count: Optional[int] = 0
    processing_status: str
    upload_date: datetime

    class Config:
        from_attributes = True

class DocumentRenameRequest(BaseModel):
    filename: str

class ConversationCreateRequest(BaseModel):
    title: Optional[str] = None
    document_id: Optional[str] = None

class ConversationUpdateRequest(BaseModel):
    title: Optional[str] = None
    document_id: Optional[str] = None

class MessageCreateRequest(BaseModel):
    role: str
    content: str
    sources: Optional[List[Any]] = None

class MessageResponse(BaseModel):
    id: int
    conversation_id: str
    role: str
    content: str
    sources: Optional[List[Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ConversationSummaryResponse(BaseModel):
    id: str
    title: str
    document_id: Optional[str] = None
    document_name: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    last_message: Optional[str] = None

    class Config:
        from_attributes = True

class ConversationDetailResponse(BaseModel):
    id: str
    title: str
    document_id: Optional[str] = None
    document: Optional[DocumentResponse] = None
    created_at: datetime
    updated_at: datetime
    messages: List[MessageResponse] = []

    class Config:
        from_attributes = True
