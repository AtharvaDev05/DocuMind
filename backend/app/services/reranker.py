from typing import List, Dict, Any, Optional
from sentence_transformers import CrossEncoder
import os

RERANKER_MODEL_NAME = os.getenv("RERANKER_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")

_reranker_instance: Optional[CrossEncoder] = None

def get_reranker() -> Optional[CrossEncoder]:
    global _reranker_instance
    if _reranker_instance is None:
        try:
            _reranker_instance = CrossEncoder(RERANKER_MODEL_NAME)
        except Exception as e:
            print(f"[Reranker] Warning: Could not initialize CrossEncoder ({e}). Falling back to hybrid scores.")
            return None
    return _reranker_instance

def rerank_passages(
    query: str,
    candidates: List[Dict[str, Any]],
    top_n: int = 5
) -> List[Dict[str, Any]]:
    """
    Reranks candidate passages using a Cross-Encoder model.
    """
    if not candidates:
        return []

    reranker = get_reranker()
    if reranker is None:
        # Fallback to current ranking (e.g. RRF or dense score)
        return candidates[:top_n]

    pairs = [[query, cand["text"]] for cand in candidates]

    try:
        scores = reranker.predict(pairs)
        for cand, score in zip(candidates, scores):
            cand["rerank_score"] = float(score)

        # Sort descending by cross-encoder score
        reranked = sorted(candidates, key=lambda x: x["rerank_score"], reverse=True)
        return reranked[:top_n]

    except Exception as e:
        print(f"[Reranker] Prediction error ({e}). Returning original candidates.")
        return candidates[:top_n]

