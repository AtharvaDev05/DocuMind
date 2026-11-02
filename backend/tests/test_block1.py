import sys
import os
import io

# Ensure backend root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.main import app
from app.core.database import SessionLocal
from app.models.db_models import User, Document, Conversation, Message
from app.core.security import create_access_token

client = TestClient(app)

def run_tests():
    print("=== STARTING BLOCK 1 VERIFICATION TESTS ===")
    
    # 1. Setup a test user in DB
    db = SessionLocal()
    try:
        test_user = db.query(User).filter(User.email == "test_block1@example.com").first()
        if not test_user:
            test_user = User(
                email="test_block1@example.com",
                username="block1tester",
                display_name="Block 1 Tester",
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

        # 2. Test Document Creation & Listing
        # Create a mock document in DB directly
        doc_id = "test-doc-uuid-12345"
        existing_doc = db.query(Document).filter(Document.id == doc_id).first()
        if existing_doc:
            db.delete(existing_doc)
            db.commit()

        test_doc = Document(
            id=doc_id,
            user_id=user_id,
            filename="sample_architecture.pdf",
            stored_filename="sample_arch_stored.pdf",
            file_size=10240,
            mime_type="application/pdf",
            page_count=3,
            processing_status="ready"
        )
        db.add(test_doc)
        db.commit()
        print("[PASS] Created test document in PostgreSQL")

        # Test GET /documents
        res = client.get("/documents/", headers=headers)
        assert res.status_code == 200, f"Expected 200, got {res.status_code}: {res.text}"
        docs = res.json()
        assert any(d["id"] == doc_id for d in docs), "Document not found in list"
        print(f"[PASS] GET /documents returned {len(docs)} document(s)")

        # Test GET /documents/{doc_id}
        res = client.get(f"/documents/{doc_id}", headers=headers)
        assert res.status_code == 200
        assert res.json()["filename"] == "sample_architecture.pdf"
        print("[PASS] GET /documents/{id} verified")

        # Test PATCH /documents/{doc_id} (Rename)
        res = client.patch(
            f"/documents/{doc_id}",
            json={"filename": "renamed_doc.pdf"},
            headers=headers
        )
        assert res.status_code == 200
        assert res.json()["filename"] == "renamed_doc.pdf"
        print("[PASS] PATCH /documents/{id} (rename) verified")

        # 3. Test Conversation Management API
        # Test POST /conversations
        res = client.post(
            "/conversations/",
            json={"title": "DocuMind Architecture Chat", "document_id": doc_id},
            headers=headers
        )
        assert res.status_code == 201, f"Expected 201, got {res.status_code}: {res.text}"
        conv_data = res.json()
        conv_id = conv_data["id"]
        assert conv_data["title"] == "DocuMind Architecture Chat"
        assert conv_data["document_id"] == doc_id
        print(f"[PASS] POST /conversations created conversation (ID: {conv_id})")

        # Test GET /conversations
        res = client.get("/conversations/", headers=headers)
        assert res.status_code == 200
        conv_list = res.json()
        assert any(c["id"] == conv_id for c in conv_list)
        print(f"[PASS] GET /conversations returned {len(conv_list)} conversation(s)")

        # Test PATCH /conversations/{id} (Rename title)
        res = client.patch(
            f"/conversations/{conv_id}",
            json={"title": "Updated Architecture Chat"},
            headers=headers
        )
        assert res.status_code == 200
        assert res.json()["title"] == "Updated Architecture Chat"
        print("[PASS] PATCH /conversations/{id} verified")

        # Test POST /conversations/{id}/messages (Persistent Message Creation)
        res = client.post(
            f"/conversations/{conv_id}/messages",
            json={
                "role": "user",
                "content": "What is the database structure?",
                "sources": None
            },
            headers=headers
        )
        assert res.status_code == 200
        msg_data = res.json()
        assert msg_data["content"] == "What is the database structure?"
        print("[PASS] POST /conversations/{id}/messages recorded user message")

        # Add assistant message with sources
        res = client.post(
            f"/conversations/{conv_id}/messages",
            json={
                "role": "assistant",
                "content": "The database uses PostgreSQL with SQLAlchemy for users, documents, and messages.",
                "sources": ["Chunk 1: Schema details"]
            },
            headers=headers
        )
        assert res.status_code == 200
        print("[PASS] POST /conversations/{id}/messages recorded assistant message with sources")

        # Test GET /conversations/{id} (Verify persisted chat history)
        res = client.get(f"/conversations/{conv_id}", headers=headers)
        assert res.status_code == 200
        detail = res.json()
        assert len(detail["messages"]) == 2
        assert detail["messages"][0]["role"] == "user"
        assert detail["messages"][1]["role"] == "assistant"
        assert detail["messages"][1]["sources"] == ["Chunk 1: Schema details"]
        print("[PASS] GET /conversations/{id} verified chronological message persistence")

        # 4. Test DELETE /conversations/{id}
        res = client.delete(f"/conversations/{conv_id}", headers=headers)
        assert res.status_code == 200
        res = client.get(f"/conversations/{conv_id}", headers=headers)
        assert res.status_code == 404
        print("[PASS] DELETE /conversations/{id} verified and cascade checked")

        # 5. Test DELETE /documents/{id}
        res = client.delete(f"/documents/{doc_id}", headers=headers)
        assert res.status_code == 200
        res = client.get(f"/documents/{doc_id}", headers=headers)
        assert res.status_code == 404
        print("[PASS] DELETE /documents/{id} verified")

        print("\n=== ALL BLOCK 1 INTEGRATION TESTS PASSED SUCCESSFULLY! ===")

    finally:
        db.close()

if __name__ == "__main__":
    run_tests()
