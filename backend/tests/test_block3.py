import sys
import os

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.utils.text_splitter import split_pdf_pages, deduplicate_chunks
from app.services.hybrid_search import perform_hybrid_search, tokenize_for_bm25
from app.services.reranker import rerank_passages
from app.services.evaluation import precision_at_k, recall_at_k, reciprocal_rank, mean_reciprocal_rank, evaluate_retrieval_batch
from app.core.database import SessionLocal
from app.models.db_models import User, Document, Conversation
from app.core.security import create_access_token
from fastapi.testclient import TestClient
from unittest.mock import patch
from app.main import app

client = TestClient(app)

def run_tests():
    print("=== STARTING BLOCK 3 VERIFICATION TESTS ===")

    # 1. Test Page-aware Chunking & Deduplication
    mock_pages = [
        {"page_number": 1, "text": "DocuMind Architecture Overview. The system uses React and FastAPI. Ingestion processes PDFs into semantic vectors."},
        {"page_number": 1, "text": "DocuMind Architecture Overview. The system uses React and FastAPI. Ingestion processes PDFs into semantic vectors."}, # duplicate
        {"page_number": 2, "text": "PostgreSQL handles persistence for conversations and messages. ChromaDB handles vector storage for high dimensional embeddings."}
    ]
    chunks = split_pdf_pages(mock_pages, chunk_size=300, chunk_overlap=50)
    assert len(chunks) == 3
    assert chunks[0]["page_number"] == 1
    assert chunks[2]["page_number"] == 2
    print(f"[PASS] Page-aware chunking preserved page numbers: {[c['page_number'] for c in chunks]}")

    unique_chunks = deduplicate_chunks(chunks)
    assert len(unique_chunks) == 2, f"Expected 2 unique chunks after deduplication, got {len(unique_chunks)}"
    print("[PASS] Duplicate detection correctly filtered redundant passages")

    # 2. Test Retrieval Evaluation Metrics (Precision@K, Recall@K, MRR)
    # Ground truth: doc 101 and 102 are relevant
    retrieved = [103, 101, 105, 102, 106]
    truth = {101, 102}

    p3 = precision_at_k(retrieved, truth, k=3)
    assert p3 == 1/3, f"Expected 0.333, got {p3}"
    r3 = recall_at_k(retrieved, truth, k=3)
    assert r3 == 1/2, f"Expected 0.5, got {r3}"
    rr = reciprocal_rank(retrieved, truth)
    assert rr == 1/2, f"Expected 0.5 (rank 2), got {rr}"

    batch_eval = evaluate_retrieval_batch([
        {"retrieved_ids": [101, 102], "ground_truth_ids": [101]},
        {"retrieved_ids": [105, 101], "ground_truth_ids": [101]}
    ], k=2)
    assert batch_eval["precision@2"] == 0.5
    assert batch_eval["mrr"] == 0.75
    print(f"[PASS] Retrieval Evaluation Metrics verified (Precision@K, Recall@K, MRR)")

    # 3. Test Hybrid Search (Dense + BM25 + RRF)
    # Mock query_embeddings return
    mock_candidates = {
        "documents": [[
            "The quick brown fox jumps over the lazy dog.",
            "PostgreSQL database handles chat persistence.",
            "FastAPI handles high-speed asynchronous REST endpoints."
        ]],
        "metadatas": [[
            {"document_id": "d1", "filename": "animals.pdf", "page_number": 1, "chunk_index": 0},
            {"document_id": "d2", "filename": "database.pdf", "page_number": 3, "chunk_index": 1},
            {"document_id": "d3", "filename": "backend.pdf", "page_number": 2, "chunk_index": 2}
        ]],
        "distances": [[0.2, 0.4, 0.5]]
    }

    with patch("app.services.hybrid_search.query_embeddings", return_value=mock_candidates), \
         patch("app.services.hybrid_search.create_query_embedding", return_value=[0.1]*384):
        hybrid_res = perform_hybrid_search(
            query="PostgreSQL database",
            user_id=1,
            candidate_k=3
        )
        assert len(hybrid_res) == 3
        # In hybrid search for "PostgreSQL database", the database chunk should be boosted by BM25!
        assert hybrid_res[0]["filename"] == "database.pdf"
        assert "rrf_score" in hybrid_res[0]
        print(f"[PASS] Hybrid Search successfully boosted matching keyword passage: {hybrid_res[0]['filename']} (RRF: {hybrid_res[0]['rrf_score']:.4f})")

    # 4. Test Cross-Encoder Reranking
    rerank_input = [
        {"text": "Random irrelevant text about weather and rain.", "page_number": 1, "filename": "weather.pdf"},
        {"text": "PostgreSQL relational database provides persistent ACID transactions for conversations.", "page_number": 4, "filename": "architecture.pdf"}
    ]
    reranked = rerank_passages(
        query="Which database stores conversation history?",
        candidates=rerank_input,
        top_n=2
    )
    assert len(reranked) == 2
    assert reranked[0]["filename"] == "architecture.pdf"
    assert "rerank_score" in reranked[0]
    print(f"[PASS] Cross-Encoder Reranker prioritized top relevant document: {reranked[0]['filename']} (Score: {reranked[0]['rerank_score']:.4f})")

    # 5. Test End-to-End /query with structured source citations and multi-PDF scoping
    db = SessionLocal()
    try:
        test_user = db.query(User).filter(User.email == "test_block3@example.com").first()
        if not test_user:
            test_user = User(
                email="test_block3@example.com",
                username="block3tester",
                display_name="Block 3 Tester",
                hashed_password="fakehashforauthtest",
                auth_provider="local"
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)

        token = create_access_token({"sub": str(test_user.id)})
        headers = {"Authorization": f"Bearer {token}"}

        # Mock query flow
        with patch("app.routes.query.perform_hybrid_search", return_value=[
            {
                "text": "Authentication uses JWT Bearer tokens.",
                "document_id": "doc-auth",
                "filename": "security_guide.pdf",
                "page_number": 7,
                "rrf_score": 0.03
            }
        ]), patch("app.routes.query.rerank_passages", return_value=[
            {
                "text": "Authentication uses JWT Bearer tokens.",
                "document_id": "doc-auth",
                "filename": "security_guide.pdf",
                "page_number": 7,
                "rerank_score": 2.45
            }
        ]), patch("app.routes.query.generate_answer", return_value="The application uses JWT Bearer tokens for authentication."):
            res = client.post(
                "/query/",
                json={"question": "How does authentication work?", "document_ids": ["doc-auth", "doc-other"]},
                headers=headers
            )
            assert res.status_code == 200
            data = res.json()
            assert len(data["sources"]) == 1
            citation = data["sources"][0]
            assert citation["filename"] == "security_guide.pdf"
            assert citation["page_number"] == 7
            assert "score" in citation
            print(f"[PASS] End-to-end /query returned structured source citations: {citation['filename']} (Page {citation['page_number']})")

    finally:
        db.close()

    print("\n=== ALL BLOCK 3 INTEGRATION TESTS PASSED SUCCESSFULLY! ===")

if __name__ == "__main__":
    run_tests()
