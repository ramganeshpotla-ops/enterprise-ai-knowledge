
from app.services.embedding_service import generate_embedding
from app.services.vector_store import search_similar_chunks


def retrieve_relevant_chunks(
    query: str,
    top_k: int = 5,
    max_distance: float = 0.70
) -> dict:

    # Validate user input
    if not query or not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    if not 0 <= max_distance <= 2:
        raise ValueError("max_distance must be between 0 and 2.")

    # Step 1: Generate query embedding
    query_embedding = generate_embedding(query.strip())

    # Step 2: Search similar chunks in ChromaDB
    results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=top_k
    )

    # Step 3: Extract search results
    ids = results["ids"][0]
    documents = results["documents"][0]
    metadatas = results["metadatas"][0]
    distances = results["distances"][0]

    # Step 4: Apply relevance filtering
    retrieved_chunks = []

    for chunk_id, content, metadata, distance in zip(
        ids,
        documents,
        metadatas,
        distances
    ):
        if distance > max_distance:
            continue

        retrieved_chunks.append({
            "chunk_id": chunk_id,
            "document_id": metadata["document_id"],
            "chunk_index": metadata["chunk_index"],
            "content": content,
            "distance": distance
        })

    # Step 5: Return relevant chunks
    return {
        "query": query.strip(),
        "total_results": len(retrieved_chunks),
        "chunks": retrieved_chunks
    }


