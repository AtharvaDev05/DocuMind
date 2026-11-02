import sys
import os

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
    print("=== STARTING BLOCK 2 VERIFICATION TESTS ===")
    
    db = SessionLocal()
    try:
        # 1. Setup a test user
        test_user = db.query(User).filter(User.email == "test_block2@example.com").first()
        if not test_user:
            test_user = User(
                email="test_block2@example.com",
                username="block2tester",
                display_name="Block 2 Tester",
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

        # 2. Setup two documents to test multi-PDF support
        doc1_id = "doc-alpha-111"
        doc2_id = "doc-beta-222"

        for did, fname in [(doc1_id, "contract_a.pdf"), (doc2_id, "finance_report.pdf")]:
            existing = db.query(Document).filter(Document.id == did).first()
            if existing:
                db.delete(existing)
                db.commit()
            doc = Document(
                id=did,
                user_id=user_id,
                filename=fname,
                stored_filename=f"{did}_{fname}",
                file_size=20480,
                mime_type="application/pdf",
                page_count=5,
                processing_status="ready"
            )
            db.add(doc)
            db.commit()
        print("[PASS] Created 2 distinct test documents in PostgreSQL")

        # Verify listing multiple documents
        res = client.get("/documents/", headers=headers)
        assert res.status_code == 200
        docs = res.json()
        doc_ids = [d["id"] for d in docs]
        assert doc1_id in doc_ids and doc2_id in doc_ids
        print(f"[PASS] /documents returned multiple documents: {len(docs)} documents listed")

        # 3. Create a conversation scoped to doc 1
        res = client.post(
            "/conversations/",
            json={"title": "New Conversation", "document_id": doc1_id},
            headers=headers
        )
        assert res.status_code == 201
        conv1_id = res.json()["id"]
        assert res.json()["title"] == "New Conversation"
        assert res.json()["document_id"] == doc1_id
        print(f"[PASS] Created conversation scoped to doc1 ({conv1_id})")

        # 4. Test multi-turn conversational query with mock Gemini
        # We'll mock `generate_answer` to verify it receives both context and history
        captured_calls = []

        def mock_generate_answer(context, question, chat_history=None):
            captured_calls.append({
                "context": context,
                "question": question,
                "history": chat_history or []
            })
            return f"Answer for '{question}' grounded in context with {len(chat_history or [])} prior messages."

        mock_hybrid_results = [
            {"text": "Contract clause 12: Either party may terminate with 30 days written notice.", "document_id": doc1_id, "filename": "contract_a.pdf", "page_number": 1, "rrf_score": 0.05}
        ]

        with patch("app.routes.query.generate_answer", side_effect=mock_generate_answer), \
             patch("app.routes.query.perform_hybrid_search", return_value=mock_hybrid_results), \
             patch("app.routes.query.rerank_passages", return_value=mock_hybrid_results):
            # Turn 1: First question
            q1 = "What is the termination clause in contract A?"
            res1 = client.post(
                "/query/",
                json={"question": q1, "conversation_id": conv1_id, "document_id": doc1_id},
                headers=headers
            )
            assert res1.status_code == 200
            data1 = res1.json()
            assert "Answer for" in data1["answer"]

            # Check that conversation was auto-titled from "New Conversation" to the question
            conv_check = client.get(f"/conversations/{conv1_id}", headers=headers).json()
            assert conv_check["title"] != "New Conversation", f"Title should have updated, got {conv_check['title']}"
            print(f"[PASS] Auto-titling verified: '{conv_check['title']}'")

            # Turn 2: Follow-up question referencing turn 1
            q2 = "Can you elaborate on the second notice period mentioned above?"
            res2 = client.post(
                "/query/",
                json={"question": q2, "conversation_id": conv1_id, "document_id": doc1_id},
                headers=headers
            )
            assert res2.status_code == 200
            data2 = res2.json()

            # Verify that mock_generate_answer was called with the prior message history!
            assert len(captured_calls) >= 2
            last_call = captured_calls[-1]
            assert last_call["question"] == q2
            history_contents = [
                m.get("content", "") if isinstance(m, dict) else getattr(m, "content", "")
                for m in last_call["history"]
            ]
            assert any(q1 in c for c in history_contents), f"Question 1 not found in conversation history: {history_contents}"
            print("[PASS] Multi-turn conversational context successfully passed to LLM generation!")

        # 5. Verify persistent messages in conversation
        conv_full = client.get(f"/conversations/{conv1_id}", headers=headers).json()
        assert len(conv_full["messages"]) == 4, f"Expected 4 messages (2 user + 2 assistant), got {len(conv_full['messages'])}"
        assert conv_full["messages"][0]["role"] == "user"
        assert conv_full["messages"][1]["role"] == "assistant"
        assert conv_full["messages"][2]["role"] == "user"
        assert conv_full["messages"][3]["role"] == "assistant"
        print("[PASS] Full 4-turn conversation history persisted and retrieved from PostgreSQL")

        # 6. Switch conversation to Document 2
        res_switch = client.patch(
            f"/conversations/{conv1_id}",
            json={"document_id": doc2_id},
            headers=headers
        )
        assert res_switch.status_code == 200
        assert res_switch.json()["document_id"] == doc2_id
        print("[PASS] Dynamic conversation document switching verified")

        # 7. Cleanup
        client.delete(f"/conversations/{conv1_id}", headers=headers)
        client.delete(f"/documents/{doc1_id}", headers=headers)
        client.delete(f"/documents/{doc2_id}", headers=headers)
        print("[PASS] Test cleanup completed")

        print("\n=== ALL BLOCK 2 INTEGRATION TESTS PASSED SUCCESSFULLY! ===")

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
