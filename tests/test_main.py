import pytest
from pathlib import Path
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.models.document_chunk import DocumentChunk
from app.api.main import app
from app.database import Base, get_db


client = TestClient(app)

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200

    assert response.json() == {
        "status" : "healthy",
        "message" : "Application is running"
    }

def test_create_document():
    response = client.post("/documents",
                           json ={
                                 "title": "Employee Handbook",
                                 "filename": "handbook.pdf"   
                           })
    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Employee Handbook"
    assert data["filename"] == "handbook.pdf"
    assert "id" in data
    assert isinstance(data["id"], str)

def test_create_document_missing_filename():
    response = client.post("/documents"
                           ,json ={
                                 "title": "Employee Handbook"  
                           })
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == [
    "body",
    "filename"
]

    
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
    # Create a document first
    create_response = client.post(
        "/documents",
        json={
            "title" : "company policy",
            "filename" : "salary.pdf"
        }
        
   )
    

    document_id = create_response.json()["id"]

    response = client.get(f"/documents/{document_id}")

    assert response.status_code == 200
    assert response.json()["id"] == document_id
    assert response.json()["title"] == "company policy"

# get test for invalid

def test_get_document_by_id_not_found():
    response = client.get("/documents/invalid-id")

    assert response.status_code == 404
    assert response.json() == {"detail": "Document not found"}

#put test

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

# delete test

def test_delete_document():
      create_response = client.post(
             "/documents",
             json={
                 "title" : "company policy",
                 "filename" : "salary.pdf"
             }
             
        )
      document_id = create_response.json()["id"]

      delete_response = client.delete(f"/documents/{document_id}")
      assert delete_response.status_code == 200
      assert delete_response.json() == {"message": "Document deleted successfully"}
      assert client.get(f"/documents/{document_id}").status_code == 404

# invalid id test for delete

def test_delete_document_not_found():
        response = client.delete("/documents/invalid-id")
        assert response.status_code == 404
        assert response.json() == {"detail": "Document not found"}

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



def test_upload_valid_pdf():
    sample_pdf_path = Path(__file__).resolve().parents[1] / "sample.pdf"

    with open(sample_pdf_path, "rb") as pdf_file:
        response = client.post(
            "/documents/upload",
            data={"title": "Test PDF"},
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

    assert data["title"] == "Test PDF"
    assert data["filename"] == "sample.pdf"
    assert data["id"]
    assert data["file_path"]
    assert data["extracted_text"]
    assert "Northstar Solutions" in data["extracted_text"]
    retrieved_response = client.get(f"/documents/{data['id']}")

    assert retrieved_response.status_code == 200
    assert retrieved_response.json()["extracted_text"] == data["extracted_text"]
        # Verify generated chunks are stored in the database
    db = TestingSessionLocal()

    try:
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

    finally:
        db.close()

    saved_file = Path(data["file_path"])
    assert saved_file.exists()

    saved_file.unlink()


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
