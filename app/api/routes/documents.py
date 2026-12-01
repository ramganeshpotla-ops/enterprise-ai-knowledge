
from sqlalchemy.orm import Session 
from app.database import get_db
from app.models.document import Document
from fastapi import APIRouter,HTTPException,Depends
from app.schemas.document import DocumentCreate,DocumentResponse
import uuid
from sqlalchemy import select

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