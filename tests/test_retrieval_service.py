
from app.services import retrieval_service


def test_retrieve_relevant_chunks(monkeypatch):

    def mock_embedding(query):
        return [0.1, 0.2, 0.3]

    def mock_search(query_embedding, top_k):
        return {
            "ids": [["chunk-1"]],
            "documents": [["FastAPI is a Python framework."]],
            "metadatas": [[
                {
                    "document_id": "doc-1",
                    "chunk_index": 0
                }
            ]],
            "distances": [[0.25]]
        }

    monkeypatch.setattr(
        retrieval_service,
        "generate_embedding",
        mock_embedding
    )

    monkeypatch.setattr(
        retrieval_service,
        "search_similar_chunks",
        mock_search
    )

    result = retrieval_service.retrieve_relevant_chunks(
        "What is FastAPI?",
        top_k=1
    )

    assert result["query"] == "What is FastAPI?"
    assert result["total_results"] == 1
    assert result["chunks"][0]["chunk_id"] == "chunk-1"
    assert result["chunks"][0]["content"] == "FastAPI is a Python framework."
    assert result["chunks"][0]["document_id"] == "doc-1"
    assert result["chunks"][0]["chunk_index"] == 0
    assert result["chunks"][0]["distance"] == 0.25


def test_retrieve_rejects_empty_query():

    import pytest

    with pytest.raises(ValueError):
        retrieval_service.retrieve_relevant_chunks("   ")
