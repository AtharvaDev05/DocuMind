from typing import List, Union
from sentence_transformers import SentenceTransformer
import os
from dotenv import load_dotenv

load_dotenv()

EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# Cache model instance
_model_instance = None

def get_embedding_model() -> SentenceTransformer:
    global _model_instance
    if _model_instance is None:
        _model_instance = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _model_instance

def create_embeddings(chunks: List[str]):
    model = get_embedding_model()
    embeddings = model.encode(chunks)
    return embeddings

def create_query_embedding(question: str):
    model = get_embedding_model()
    embedding = model.encode(question)
    return embedding
