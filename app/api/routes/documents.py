
from sqlalchemy.orm import Session
from sqlalchemy import select
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form

import uuid
from pathlib import Path

from app.database import get_db
from app.models.document import Document
from app.models.document_chunk import DocumentChunk
from app.schemas.document import DocumentCreate, DocumentResponse

from app.storage import save_file
from app.services.pdf_service import extract_text_from_pdf
from app.services.chunking_service import chunk_text_by_separators
from app.services.embedding_service import generate_embedding
from app.services.vector_store import store_chunk_embedding
from app.models.vector_cleanup_task import VectorCleanupTask
from app.services.vector_cleanup_service import process_vector_cleanup

router = APIRouter()


# GET ALL DOCUMENTS
@router.get("/documents", response_model=list[DocumentResponse])
def get_documents(db: Session = Depends(get_db)):
    return db.scalars(select(Document)).all()


# CREATE DOCUMENT
@router.post(
    "/documents",
    status_code=201,
    response_model=DocumentResponse
)
def create_document(
    document: DocumentCreate,
    db: Session = Depends(get_db)
):
    new_document = Document(
        id=str(uuid.uuid4()),
        title=document.title,
        filename=document.filename
    )

    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    return new_document


# GET DOCUMENT BY ID
@router.get(
    "/documents/{document_id}",
    response_model=DocumentResponse
)
def get_document_by_id(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document


# UPDATE DOCUMENT
@router.put(
    "/documents/{document_id}",
    response_model=DocumentResponse
)
def update_document(
    document_id: str,
    updated_document: DocumentCreate,
    db: Session = Depends(get_db)
):
    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    document.title = updated_document.title
    document.filename = updated_document.filename

    db.commit()
    db.refresh(document)

    return document


# DELETE DOCUMENT
@router.delete("/documents/{document_id}")
def delete_document(
    document_id: str,
    db: Session = Depends(get_db)
):
    document = db.get(Document, document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    # Create a durable cleanup task
    cleanup_task = VectorCleanupTask(
        document_id=document_id,
        status="pending"
    )

    try:
        db.add(cleanup_task)
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()
        raise

    # Attempt vector cleanup after SQLite commit
    process_vector_cleanup(cleanup_task, db)

    return {
        "message": "Document deleted successfully"
    }
# UPLOAD PDF + EXTRACT TEXT + CHUNK + EMBED + STORE
@router.post(
    "/documents/upload",
    status_code=201,
    response_model=DocumentResponse
)
def upload_document(
    title: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Step 1: Validate filename extension
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf":
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    # Step 2: Validate PDF signature
    file_header = file.file.read(5)
    file.file.seek(0)

    if file_header != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    # Step 3: Save uploaded file
    file_path = save_file(file)

    # Step 4: Extract PDF text
    extracted_text = extract_text_from_pdf(file_path)

    # Step 5: Split extracted text into chunks
    chunks = chunk_text_by_separators(
        text=extracted_text,
        chunk_size=1000,
        overlap=150
    )

    # Step 6: Create document record
    new_document = Document(
        id=str(uuid.uuid4()),
        title=title,
        extracted_text=extracted_text,
        filename=file.filename,
        file_path=file_path
    )

    # Step 7: Create document chunk records
    for index, chunk_content in enumerate(chunks):
        document_chunk = DocumentChunk(
            id=str(uuid.uuid4()),
            chunk_index=index,
            content=chunk_content
        )

        new_document.chunks.append(document_chunk)

    # Step 8: Save document and chunks in SQLite
    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    # Step 9: Generate and store chunk embeddings
    for chunk in new_document.chunks:
        embedding = generate_embedding(chunk.content)

        store_chunk_embedding(
            chunk_id=chunk.id,
            document_id=new_document.id,
            chunk_index=chunk.chunk_index,
            chunk_text=chunk.content,
            embedding=embedding
        )

    return new_document
