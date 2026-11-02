from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from app.routes.uploads import router as upload_router
from app.routes.documents import router as documents_router
from app.routes.conversations import router as conversations_router
from app.routes.query import router as query_router
from app.routes.auth import router as auth_router
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="DocuMind API",
    version="1.1.0",
    description="Intelligent RAG document intelligence and conversation API."
)

app.add_middleware(
    SessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "super-secret-key-fallback")
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "DocuMind API is running!"
    }

app.include_router(auth_router)
app.include_router(upload_router, prefix="/upload", tags=["Upload"])
app.include_router(documents_router)
app.include_router(conversations_router)
app.include_router(query_router, prefix="/query", tags=["Query"])
