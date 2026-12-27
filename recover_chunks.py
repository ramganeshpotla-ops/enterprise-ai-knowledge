
import uuid

from app.database import SessionLocal
from app.models.document import Document
from app.models.document_chunk import DocumentChunk

from app.services.pdf_service import extract_text_from_pdf
from app.services.chunking_service import chunk_text_by_separators
from app.services.embedding_service import generate_embedding
from app.services.vector_store import store_chunk_embedding


def recover_documents():
    db = SessionLocal()

    try:
        documents = (
            db.query(Document)
            .filter(Document.file_path.isnot(None))
            .all()
        )

        if not documents:
            print("No PDF documents found.")
            return

        for document in documents:
            print(f"\nProcessing: {document.title}")
            print(f"Document ID: {document.id}")

            # Verify that the original PDF exists and extract its text.
            extracted_text = extract_text_from_pdf(
                document.file_path
            )

            if not extracted_text or not extracted_text.strip():
                print("ERROR: No text extracted. Skipping document.")
                continue

            # Reuse existing chunks if recovery is run again.
            chunks = (
                db.query(DocumentChunk)
                .filter(
                    DocumentChunk.document_id == document.id
                )
                .order_by(DocumentChunk.chunk_index)
                .all()
            )

            if not chunks:
                chunk_contents = chunk_text_by_separators(
                    text=extracted_text,
                    chunk_size=1000,
                    overlap=150
                )

                if not chunk_contents:
                    print("ERROR: No chunks generated.")
                    continue

                document.extracted_text = extracted_text

                for index, content in enumerate(chunk_contents):
                    new_chunk = DocumentChunk(
                        id=str(uuid.uuid4()),
                        document_id=document.id,
                        chunk_index=index,
                        content=content
                    )

                    db.add(new_chunk)

                # Save SQLite records before indexing vectors.
                db.commit()

                chunks = (
                    db.query(DocumentChunk)
                    .filter(
                        DocumentChunk.document_id == document.id
                    )
                    .order_by(DocumentChunk.chunk_index)
                    .all()
                )

                print(f"SQLite chunks created: {len(chunks)}")

            else:
                print(f"Existing SQLite chunks: {len(chunks)}")

                if not document.extracted_text:
                    document.extracted_text = extracted_text
                    db.commit()

            # Upsert each chunk into ChromaDB.
            indexed = 0

            for chunk in chunks:
                embedding = generate_embedding(chunk.content)

                store_chunk_embedding(
                    chunk_id=chunk.id,
                    document_id=document.id,
                    chunk_index=chunk.chunk_index,
                    chunk_text=chunk.content,
                    embedding=embedding
                )

                indexed += 1

            print(f"ChromaDB vectors indexed: {indexed}")

        print("\nRecovery process finished.")

    except Exception as error:
        db.rollback()
        print(f"\nRecovery error: {error}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    recover_documents()
