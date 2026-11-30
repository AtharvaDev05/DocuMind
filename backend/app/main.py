from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware
from sqlalchemy import text
from app.core.database import engine
from app.services.vector_store import client as chroma_client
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

default_origins = ["http://localhost:5173", "http://127.0.0.1:5173"]
cors_origins_env = os.getenv("CORS_ORIGINS")
allow_origins = (
    [origin.strip() for origin in cors_origins_env.split(",") if origin.strip()]
    if cors_origins_env
    else default_origins
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {
        "message": "DocuMind API is running!"
    }

@app.get("/health")
def health_check():
    """Verify PostgreSQL connection and ChromaDB availability."""
    status = {"status": "ok", "postgres": "unknown", "chromadb": "unknown"}

    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        status["postgres"] = "ok"
    except Exception as e:
        status["status"] = "degraded"
        status["postgres"] = f"error: {str(e)}"

    try:
        chroma_client.heartbeat()
        status["chromadb"] = "ok"
    except Exception as e:
        status["status"] = "degraded"
        status["chromadb"] = f"error: {str(e)}"

    if status["status"] != "ok":
        raise HTTPException(status_code=503, detail=status)

    return status

app.include_router(auth_router)
app.include_router(upload_router, prefix="/upload", tags=["Upload"])
app.include_router(documents_router)
app.include_router(conversations_router)
app.include_router(query_router, prefix="/query", tags=["Query"])
