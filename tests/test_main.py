
import pytest
from pathlib import Path
from app.models.document_chunk import DocumentChunk
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.main import app
from app.database import Base, get_db
from app.services.vector_store import collection
from app.models.vector_cleanup_task import VectorCleanupTask
import app.services.vector_cleanup_service as cleanup_service

from app.services.vector_cleanup_service import retry_pending_vector_cleanups
from app.services.vector_store import delete_document_vectors as real_delete_document_vectors


# Separate test database (in-memory SQLite)
TEST_DATABASE_URL = "sqlite://"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autocommit=False,
    autoflush=False
)


# Create test database tables
Base.metadata.create_all(bind=test_engine)


# Override production database dependency
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


# Reset database before every test
@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


# -------------------------------
# HEALTH CHECK
# -------------------------------

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "message": "Application is running"
    }


# -------------------------------
# CREATE DOCUMENT
# -------------------------------

def test_create_document():
    response = client.post(
        "/documents",
        json={
            "title": "Employee Handbook",
            "filename": "handbook.pdf"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Employee Handbook"
    assert data["filename"] == "handbook.pdf"
    assert "id" in data
    assert isinstance(data["id"], str)


def test_create_document_missing_filename():
    response = client.post(
        "/documents",
        json={
            "title": "Employee Handbook"
        }
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == [
        "body",
        "filename"
    ]


# -------------------------------
# GET DOCUMENTS
# -------------------------------

def test_get_documents():
    client.post(
        "/documents",
        json={
            "title": "Employee Handbook",
            "filename": "handbook.pdf"
        }
    )

    client.post(
        "/documents",
        json={
            "title": "Company Policy",
            "filename": "policy.pdf"
        }
    )

    response = client.get("/documents")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_get_document_by_id():
    create_response = client.post(
        "/documents",
        json={
            "title": "company policy",
            "filename": "salary.pdf"
        }
    )

    document_id = create_response.json()["id"]

    response = client.get(f"/documents/{document_id}")

    assert response.status_code == 200
    assert response.json()["id"] == document_id
    assert response.json()["title"] == "company policy"


def test_get_document_by_id_not_found():
    response = client.get("/documents/invalid-id")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Document not found"
    }


# -------------------------------
# UPDATE DOCUMENT
# -------------------------------

def test_update_document():
    create_response = client.post(
        "/documents",
        json={
            "title": "company policy",
            "filename": "salary.pdf"
        }
    )

    document_id = create_response.json()["id"]

    update_response = client.put(
        f"/documents/{document_id}",
        json={
            "title": "updated company policy",
            "filename": "updated_salary.pdf"
        }
    )

    assert update_response.status_code == 200
    assert update_response.json()["id"] == document_id
    assert update_response.json()["title"] == "updated company policy"
    assert update_response.json()["filename"] == "updated_salary.pdf"


# -------------------------------
# DELETE DOCUMENT
# -------------------------------
def test_delete_document():

    create_response = client.post(
        "/documents",
        json={
            "title": "company policy",
            "filename": "salary.pdf"
        }
    )

    document_id = create_response.json()["id"]

    # Create unique vector IDs for testing
    chunk_id = f"test-chunk-{document_id}"
    unrelated_chunk_id = f"unrelated-chunk-{document_id}"
    unrelated_document_id = f"unrelated-document-{document_id}"

    # Insert vectors for two different documents
    collection.upsert(
        ids=[chunk_id, unrelated_chunk_id],
        embeddings=[
            [0.1] * 384,
            [0.2] * 384
        ],
        metadatas=[
            {
                "document_id": document_id,
                "chunk_index": 0
            },
            {
                "document_id": unrelated_document_id,
                "chunk_index": 0
            }
        ]
    )

    try:
        # Delete the target document through the API
        delete_response = client.delete(
            f"/documents/{document_id}"
        )

        assert delete_response.status_code == 200
        assert delete_response.json() == {
            "message": "Document deleted successfully"
        }

        # Verify SQLite deletion
        assert client.get(
            f"/documents/{document_id}"
        ).status_code == 404

        # Verify target document vectors are deleted
        deleted_vectors = collection.get(
            where={"document_id": document_id}
        )

        assert deleted_vectors["ids"] == []

        # Verify unrelated document vectors still exist
        unrelated_vectors = collection.get(
            where={"document_id": unrelated_document_id}
        )

        assert unrelated_chunk_id in unrelated_vectors["ids"]

    finally:
        # Clean up test vectors
        collection.delete(
            ids=[chunk_id, unrelated_chunk_id]
        )

def test_delete_document_not_found():
    response = client.delete("/documents/invalid-id")

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Document not found"
    }


def test_upload_valid_pdf():
    sample_pdf = (
        Path(__file__).resolve().parents[1] / "sample.pdf"
    )

    with open(sample_pdf, "rb") as pdf_file:
        response = client.post(
            "/documents/upload",
            data={"title": "Employee Handbook"},
            files={
                "file": (
                    "sample.pdf",
                    pdf_file,
                    "application/pdf"
                )
            }
        )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Employee Handbook"
    assert data["filename"] == "sample.pdf"
    assert "id" in data
    assert "Northstar Solutions" in data["extracted_text"]

    # Step 1: Open test database session
    db = TestingSessionLocal()
    chunk_ids = []

    try:
        # Step 2: Retrieve chunks from SQLite
        chunks = (
            db.query(DocumentChunk)
            .filter_by(document_id=data["id"])
            .order_by(DocumentChunk.chunk_index)
            .all()
        )

        assert len(chunks) > 0

        for index, chunk in enumerate(chunks):
            assert chunk.document_id == data["id"]
            assert chunk.chunk_index == index
            assert chunk.content.strip()

        # Step 3: Retrieve corresponding vectors from ChromaDB
        chunk_ids = [chunk.id for chunk in chunks]

        vector_records = collection.get(
            ids=chunk_ids,
            include=["metadatas"]
        )

        # Step 4: Verify vector records
        assert set(vector_records["ids"]) == set(chunk_ids)
        assert len(vector_records["ids"]) == len(chunks)

        for metadata in vector_records["metadatas"]:
            assert metadata["document_id"] == data["id"]

    finally:
        # Clean up test vectors
        if chunk_ids:
            collection.delete(ids=chunk_ids)

        db.close()


# -------------------------------
# INVALID FILE UPLOAD TESTS
# -------------------------------



def test_upload_invalid_extension():
    response = client.post(
        "/documents/upload",
        data={"title": "Invalid File"},
        files={
            "file": (
                "sample.txt",
                b"This is a text file",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Only PDF files are allowed"


def test_upload_fake_pdf():
    response = client.post(
        "/documents/upload",
        data={"title": "Fake PDF"},
        files={
            "file": (
                "fake.pdf",
                b"This is not a PDF",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid PDF file"

def test_vector_cleanup_retries_after_failure(monkeypatch):

    # Create a document
    response = client.post(
        "/documents",
        json={
            "title": "Recovery Test",
            "filename": "recovery.pdf"
        }
    )

    document_id = response.json()["id"]

    chunk_id = f"recovery-chunk-{document_id}"

    # Insert a test vector
    collection.upsert(
        ids=[chunk_id],
        embeddings=[[0.1] * 384],
        metadatas=[
            {
                "document_id": document_id,
                "chunk_index": 0
            }
        ]
    )

    # Simulate ChromaDB failure
    def simulate_failure(document_id):
        raise RuntimeError("ChromaDB temporarily unavailable")

    monkeypatch.setattr(
        cleanup_service,
        "delete_document_vectors",
        simulate_failure
    )

    db = TestingSessionLocal()

    try:
        # Delete document while ChromaDB is unavailable
        delete_response = client.delete(
            f"/documents/{document_id}"
        )

        assert delete_response.status_code == 200

        # Verify document deletion
        assert client.get(
            f"/documents/{document_id}"
        ).status_code == 404

        # Verify cleanup task remains pending
        task = db.query(VectorCleanupTask).filter_by(
            document_id=document_id
        ).one()

        assert task.status == "pending"
        assert task.attempts == 1
        assert "temporarily unavailable" in task.last_error

        # Restore ChromaDB deletion service
        monkeypatch.setattr(
            cleanup_service,
            "delete_document_vectors",
            real_delete_document_vectors
        )

        # Retry pending cleanup tasks
        retry_pending_vector_cleanups(db)

        # Verify successful recovery
        assert task.status == "completed"
        assert task.attempts == 2
        assert task.last_error is None

        # Verify vector was removed
        remaining_vectors = collection.get(
            ids=[chunk_id]
        )

        assert remaining_vectors["ids"] == []

    finally:
        collection.delete(ids=[chunk_id])
        db.close()


# -------------------------------
# RAG QUESTION API TESTS
# -------------------------------


def test_ask_question_success(monkeypatch):

    def mock_answer_question(query, db, top_k):
        assert query == "What is FastAPI?"
        assert top_k == 5

        return {
            "answer": "FastAPI is a modern Python web framework.",
            "sources": [
                {
                    "document_id": "doc-1",
                    "title": "AI Engineer Notes",
                    "filename": "ai_engineer_notes.pdf",
                    "chunk_index": 0
                }
            ]
        }

    monkeypatch.setattr(
        "app.api.routes.questions.answer_question",
        mock_answer_question
    )

    response = client.post(
        "/ask",
        json={
            "question": "What is FastAPI?"
        }
    )

    assert response.status_code == 200

    assert response.json() == {
        "answer": "FastAPI is a modern Python web framework.",
        "sources": [
            {
                "document_id": "doc-1",
                "title": "AI Engineer Notes",
                "filename": "ai_engineer_notes.pdf",
                "chunk_index": 0
            }
        ]
    }



def test_ask_question_empty_query():

    response = client.post(
        "/ask",
        json={
            "question": ""
        }
    )

    assert response.status_code == 422


def test_ask_question_missing_field():

    response = client.post(
        "/ask",
        json={}
    )

    assert response.status_code == 422
