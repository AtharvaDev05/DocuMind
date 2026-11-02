import chromadb
import os
from typing import List, Dict, Any, Optional, Union
from dotenv import load_dotenv

load_dotenv()

client = chromadb.PersistentClient(
    path="./chroma_db"
)

collection = client.get_or_create_collection(
    name="pdf_documents"
)

top_k = int(os.getenv("TOP_K", 8))

def store_embeddings(
    chunks: Union[List[str], List[Dict[str, Any]]],
    embeddings,
    document_id: str,
    filename: str,
    user_id: int
):
    """
    Stores vector embeddings with rich document and page-level metadata.
    """
    ids = []
    documents_text = []
    metadatas = []

    for i, item in enumerate(chunks):
        if isinstance(item, dict):
            text = item.get("text", "")
            page_num = item.get("page_number", 1)
            chunk_idx = item.get("chunk_index", i)
        else:
            text = str(item)
            page_num = 1
            chunk_idx = i

        chunk_id = f"{document_id}_p{page_num}_c{chunk_idx}"
        ids.append(chunk_id)
        documents_text.append(text)
        metadatas.append({
            "document_id": document_id,
            "filename": filename,
            "user_id": user_id,
            "page_number": int(page_num),
            "chunk_index": int(chunk_idx)
        })

    collection.add(
        documents=documents_text,
        embeddings=embeddings.tolist() if hasattr(embeddings, "tolist") else embeddings,
        ids=ids,
        metadatas=metadatas
    )

def query_embeddings(
    query_embedding,
    user_id: int,
    document_id: Optional[Union[str, List[str]]] = None,
    n_results: Optional[int] = None
) -> Dict[str, Any]:
    """
    Queries ChromaDB vectors with user isolation and optional single- or multi-document scoping.
    """
    fetch_k = n_results or max(top_k * 3, 16)
    
    total_count = collection.count()
    if total_count > 0:
        fetch_k = min(fetch_k, total_count)

    # Build where clause
    if document_id:
        if isinstance(document_id, list):
            if len(document_id) == 1:
                where_clause = {
                    "$and": [
                        {"user_id": user_id},
                        {"document_id": document_id[0]}
                    ]
                }
            else:
                where_clause = {
                    "$and": [
                        {"user_id": user_id},
                        {"document_id": {"$in": document_id}}
                    ]
                }
        else:
            where_clause = {
                "$and": [
                    {"user_id": user_id},
                    {"document_id": document_id}
                ]
            }
    else:
        where_clause = {
            "user_id": user_id
        }

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=fetch_k,
        where=where_clause,
        include=["documents", "metadatas", "distances"]
    )
    return results

def delete_document_embeddings(document_id: str, user_id: int):
    """
    Deletes all vector embeddings associated with a specific document and user.
    """
    try:
        collection.delete(
            where={
                "$and": [
                    {"user_id": user_id},
                    {"document_id": document_id}
                ]
            }
        )
    except Exception as e:
        print(f"[VectorStore] Warning deleting embeddings for doc {document_id}: {e}")
