from typing import List, Dict, Any, Optional, Union
import re
from rank_bm25 import BM25Okapi
from app.services.embedding import create_query_embedding
from app.services.vector_store import query_embeddings

def tokenize_for_bm25(text: str) -> List[str]:
    """
    Standard lowercased alphanumeric tokenizer for BM25.
    """
    return re.findall(r"\b\w+\b", text.lower())

def perform_hybrid_search(
    query: str,
    user_id: int,
    document_id: Optional[Union[str, List[str]]] = None,
    candidate_k: int = 20,
    dense_weight: float = 0.5,
    bm25_weight: float = 0.5,
    rrf_k: int = 60
) -> List[Dict[str, Any]]:
    """
    Executes hybrid retrieval:
    1. Retrieves top candidates from ChromaDB using dense semantic embeddings.
    2. Runs BM25 sparse keyword ranking across candidates.
    3. Fuses both score ranks using Reciprocal Rank Fusion (RRF).
    """
    query_emb = create_query_embedding(query)
    chroma_res = query_embeddings(
        query_embedding=query_emb,
        user_id=user_id,
        document_id=document_id,
        n_results=candidate_k
    )

    docs = chroma_res.get("documents", [[]])[0]
    metadatas = chroma_res.get("metadatas", [[]])[0]
    distances = chroma_res.get("distances", [[]])[0]

    if not docs:
        return []

    # Assemble candidate objects
    candidates = []
    tokenized_corpus = []

    for i, doc_text in enumerate(docs):
        meta = metadatas[i] if i < len(metadatas) else {}
        dist = distances[i] if i < len(distances) else 1.0
        
        cand = {
            "text": doc_text,
            "document_id": meta.get("document_id"),
            "filename": meta.get("filename", "document.pdf"),
            "page_number": meta.get("page_number", 1),
            "chunk_index": meta.get("chunk_index", i),
            "dense_distance": dist,
            "dense_rank": i + 1,
        }
        candidates.append(cand)
        tokenized_corpus.append(tokenize_for_bm25(doc_text))

    # BM25 Scoring
    tokenized_query = tokenize_for_bm25(query)
    if tokenized_query and any(tokenized_corpus):
        bm25 = BM25Okapi(tokenized_corpus)
        bm25_scores = bm25.get_scores(tokenized_query)
        # Rank by BM25 descending
        bm25_ranked_indices = sorted(range(len(bm25_scores)), key=lambda k: bm25_scores[k], reverse=True)
        for rank, idx in enumerate(bm25_ranked_indices, start=1):
            candidates[idx]["bm25_score"] = float(bm25_scores[idx])
            candidates[idx]["bm25_rank"] = rank
    else:
        for cand in candidates:
            cand["bm25_score"] = 0.0
            cand["bm25_rank"] = cand["dense_rank"]

    # Reciprocal Rank Fusion (RRF)
    for cand in candidates:
        dense_rrf = 1.0 / (rrf_k + cand["dense_rank"])
        bm25_rrf = (1.0 / (rrf_k + cand["bm25_rank"])) if cand.get("bm25_score", 0.0) > 0 else 0.0
        cand["rrf_score"] = (dense_weight * dense_rrf) + (bm25_weight * bm25_rrf)

    # Sort candidates by combined RRF score
    candidates.sort(key=lambda x: x["rrf_score"], reverse=True)
    return candidates
