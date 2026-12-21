
from sqlalchemy.orm import Session 
from app.database import get_db
from app.models.document import Document
from app.schemas.document import DocumentCreate,DocumentResponse
import uuid
from sqlalchemy import select
from app.storage import save_file
from app.services.pdf_service import extract_text_from_pdf
from pathlib import Path
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form
from app.models.document_chunk import DocumentChunk
from app.services.chunking_service import chunk_text_by_separators


router = APIRouter()


@router.get("/documents", response_model=list[DocumentResponse])
def get_documents(db:Session = Depends(get_db)):
    return db.scalars(select(Document)).all()

@router.post("/documents", status_code=201, response_model=DocumentResponse)
def create_document(document: DocumentCreate, db: Session = Depends(get_db)):
         new_document = Document(
              id = str(uuid.uuid4()),
              title = document.title,
              filename = document.filename
         )
         db.add(new_document)
         db.commit()
         db.refresh(new_document)

         return new_document

@router.get("/documents/{document_id}", response_model=DocumentResponse)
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

@router.put("/documents/{document_id}", response_model=DocumentResponse)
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

    db.delete(document)
    db.commit()

    return {
        "message": "Document deleted successfully"
    }


@router.post("/documents/upload", status_code=201, response_model=DocumentResponse)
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

    # Step 2: Validate PDF file signature
    file_header = file.file.read(5)
    file.file.seek(0)

    if file_header != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail="Invalid PDF file"
        )

    # Step 3: Save the uploaded file
    file_path = save_file(file)
    extracted_text = extract_text_from_pdf(file_path)
    chunks = chunk_text_by_separators(
    text=extracted_text,
    chunk_size=1000,
    overlap=150
)

    # Step 4: Create database record
    new_document = Document(
        id=str(uuid.uuid4()),
        title=title,
        extracted_text=extracted_text,
        filename=file.filename,
        file_path=file_path
    )
    for index, chunk_content in enumerate(chunks):
        document_chunk = DocumentChunk(
            id=str(uuid.uuid4()),
            chunk_index=index,
            content=chunk_content
        )

        new_document.chunks.append(document_chunk)
    

    # Step 5: Save record in SQLite
    db.add(new_document)
    db.commit()
    db.refresh(new_document)

    return new_document
