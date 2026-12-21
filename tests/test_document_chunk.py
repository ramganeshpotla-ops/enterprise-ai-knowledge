
import uuid
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.document import Base, Document
from app.models.document_chunk import DocumentChunk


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


@pytest.fixture
def db():
    Base.metadata.create_all(bind=test_engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


def test_document_can_have_multiple_chunks(db):

    document = Document(
        id=str(uuid.uuid4()),
        title="Employee Handbook",
        filename="handbook.pdf"
    )

    chunk1 = DocumentChunk(
        id=str(uuid.uuid4()),
        chunk_index=0,
        content="Company introduction."
    )

    chunk2 = DocumentChunk(
        id=str(uuid.uuid4()),
        chunk_index=1,
        content="Employee policies."
    )

    document.chunks.append(chunk1)
    document.chunks.append(chunk2)

    db.add(document)
    db.commit()

    retrieved_document = db.get(Document, document.id)

    assert retrieved_document is not None
    assert len(retrieved_document.chunks) == 2

    assert retrieved_document.chunks[0].content == (
        "Company introduction."
    )

    assert retrieved_document.chunks[1].content == (
        "Employee policies."
    )

    assert chunk1.document_id == document.id
    assert chunk2.document_id == document.id
def test_deleting_document_deletes_its_chunks(db):

    document = Document(
        id=str(uuid.uuid4()),
        title="Employee Handbook",
        filename="handbook.pdf"
    )

    chunk = DocumentChunk(
        id=str(uuid.uuid4()),
        chunk_index=0,
        content="Company introduction."
    )

    document.chunks.append(chunk)

    db.add(document)
    db.commit()

    document_id = document.id
    chunk_id = chunk.id

    db.delete(document)
    db.commit()

    assert db.get(Document, document_id) is None
    assert db.get(DocumentChunk, chunk_id) is None