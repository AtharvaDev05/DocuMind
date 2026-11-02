import sys
import os
import json

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock
from app.main import app
from app.core.database import SessionLocal
from app.models.db_models import User, Document, Conversation, Message
from app.core.security import create_access_token

client = TestClient(app)

def run_tests():
    print("=== STARTING BLOCK 4 VERIFICATION TESTS ===")
    
    db = SessionLocal()
    try:
        # 1. Setup a test user
        test_user = db.query(User).filter(User.email == "test_block4@example.com").first()
        if not test_user:
            test_user = User(
                email="test_block4@example.com",
                username="block4tester",
                display_name="Block 4 Tester",
                hashed_password="fakehashforauthtest",
                auth_provider="local"
            )
            db.add(test_user)
            db.commit()
            db.refresh(test_user)
        
        user_id = test_user.id
        token = create_access_token({"sub": str(user_id)})
        headers = {"Authorization": f"Bearer {token}"}
        print(f"[PASS] Test user ready (ID: {user_id})")

        # 2. Setup a test document
        doc_id = "doc-summary-444"
        existing = db.query(Document).filter(Document.id == doc_id).first()
        if existing:
            db.delete(existing)
            db.commit()

        test_doc = Document(
            id=doc_id,
            user_id=user_id,
            filename="enterprise_handbook.pdf",
            stored_filename=f"{doc_id}_handbook.pdf",
            file_size=35000,
            mime_type="application/pdf",
            page_count=12,
            processing_status="ready"
        )
        db.add(test_doc)
        db.commit()
        print(f"[PASS] Test document created in PostgreSQL ({doc_id})")

        # 3. Test Suggested Questions Endpoint
        mock_questions = [
            "What are the core compliance requirements?",
            "What is the vacation policy?",
            "How are promotions determined?",
            "Who are the key executive sponsors?"
        ]
        with patch("app.routes.documents.generate_suggested_questions", return_value=mock_questions):
            res = client.get(f"/documents/{doc_id}/suggested-questions", headers=headers)
            assert res.status_code == 200
            q_data = res.json()
            assert len(q_data) == 4
            assert q_data[0] == "What are the core compliance requirements?"
            print(f"[PASS] GET /documents/{{id}}/suggested-questions returned {len(q_data)} dynamic questions")

        # 4. Test Document Summarization Endpoint
        mock_summary = "### Executive Summary\n- Enterprise policy outlines code of conduct.\n- Flexible remote working rules."
        with patch("app.routes.documents.generate_document_summary", return_value=mock_summary):
            res = client.post(f"/documents/{doc_id}/summarize", headers=headers)
            assert res.status_code == 200
            s_data = res.json()
            assert s_data["document_id"] == doc_id
            assert "Executive Summary" in s_data["summary"]
            print("[PASS] POST /documents/{id}/summarize generated structured document summary")

        # 5. Test SSE Streaming Response Endpoint (/query/stream)
        def mock_stream_tokens(*args, **kwargs):
            tokens = ["Streaming ", "token ", "one, ", "token ", "two, ", "completed."]
            for t in tokens:
                yield t

        mock_hybrid = [
            {
                "text": "Enterprise compliance section 4.1.",
                "document_id": doc_id,
                "filename": "enterprise_handbook.pdf",
                "page_number": 4,
                "rrf_score": 0.08
            }
        ]

        with patch("app.routes.query.perform_hybrid_search", return_value=mock_hybrid), \
             patch("app.routes.query.rerank_passages", return_value=mock_hybrid), \
             patch("app.routes.query.generate_answer_stream", side_effect=mock_stream_tokens):
            
            res_stream = client.post(
                "/query/stream",
                json={"question": "What is compliance rule 4.1?", "document_id": doc_id},
                headers=headers
            )
            assert res_stream.status_code == 200
            assert "text/event-stream" in res_stream.headers.get("content-type", "")

            # Parse SSE events from response body
            body_text = res_stream.text
            lines = body_text.strip().split("\n\n")
            events = []
            for line in lines:
                if line.startswith("data: "):
                    events.append(json.loads(line.replace("data: ", "")))

            # Verify Event 1 is metadata
            assert events[0]["type"] == "metadata"
            assert len(events[0]["sources"]) == 1
            assert events[0]["sources"][0]["page_number"] == 4
            conv_id = events[0]["conversation_id"]

            # Verify intermediate token events
            token_events = [e for e in events if e["type"] == "token"]
            assert len(token_events) == 6
            reconstructed_answer = "".join(e["text"] for e in token_events)
            assert reconstructed_answer == "Streaming token one, token two, completed."

            # Verify final done event
            assert events[-1]["type"] == "done"
            assert events[-1]["message_id"] is not None
            print("[PASS] POST /query/stream verified: metadata, token streaming, and done event sequence")

            # Verify message was persisted into PostgreSQL
            conv_detail = client.get(f"/conversations/{conv_id}", headers=headers).json()
            assert len(conv_detail["messages"]) == 2
            assert conv_detail["messages"][1]["role"] == "assistant"
            assert conv_detail["messages"][1]["content"] == reconstructed_answer
            assert conv_detail["messages"][1]["sources"][0]["page_number"] == 4
            print("[PASS] Streamed response successfully persisted in PostgreSQL with citations")

            # Cleanup conversation
            client.delete(f"/conversations/{conv_id}", headers=headers)

        # Cleanup test document
        client.delete(f"/documents/{doc_id}", headers=headers)
        print("[PASS] Test cleanup completed")

        print("\n=== ALL BLOCK 4 INTEGRATION TESTS PASSED SUCCESSFULLY! ===")

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()

