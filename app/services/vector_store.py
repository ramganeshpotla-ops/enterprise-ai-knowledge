import chromadb

# Initialize persistent ChromaDB client
client = chromadb.PersistentClient(
    path="./chroma_db"
)

# Create or access our collection
collection = client.get_or_create_collection(
    name="enterprise_documents",
    metadata={"hnsw:space": "cosine"}
)

def store_chunk_embedding(
    chunk_id: str,
    document_id: str,
    chunk_index: int,
    chunk_text: str,
    embedding: list[float]
) -> None:

    collection.upsert(
        ids=[str(chunk_id)],
        embeddings=[embedding],
        documents=[chunk_text],
        metadatas=[
            {
                "document_id": document_id,
                "chunk_index": chunk_index
            }
        ]
    )

def search_similar_chunks(
    query_embedding: list[float],
    top_k: int = 5
) -> dict:

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    return results

def delete_document_vectors(document_id: str) -> None:
    """
    Delete all vector records belonging to a document.
    """

    collection.delete(
        where={
            "document_id": document_id
        }
    )