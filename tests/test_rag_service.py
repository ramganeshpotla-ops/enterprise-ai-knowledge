
from app.services import rag_service


def test_answer_question_with_retrieved_context(monkeypatch):

    # Mock document retrieval
    def mock_retrieval(query, top_k):
        return {
            "query": query,
            "total_results": 1,
            "chunks": [
                {
                    "chunk_id": "chunk-1",
                    "document_id": "doc-1",
                    "chunk_index": 0,
                    "content": "FastAPI is a modern Python web framework.",
                    "distance": 0.25
                }
            ]
        }

    # Mock Claude response
    def mock_generate_answer(prompt):
        assert "FastAPI is a modern Python web framework." in prompt
        assert "What is FastAPI?" in prompt
        return "FastAPI is a modern Python web framework."

    monkeypatch.setattr(
        rag_service,
        "retrieve_relevant_chunks",
        mock_retrieval
    )

    monkeypatch.setattr(
        rag_service,
        "generate_answer",
        mock_generate_answer
    )

    answer = rag_service.answer_question(
        "What is FastAPI?",
        top_k=1
    )

    assert answer == "FastAPI is a modern Python web framework."


def test_answer_question_rejects_empty_query():
    import pytest

    with pytest.raises(ValueError):
        rag_service.answer_question("   ")


def test_answer_question_when_no_chunks_found(monkeypatch):

    monkeypatch.setattr(
        rag_service,
        "retrieve_relevant_chunks",
        lambda query, top_k: {
            "query": query,
            "total_results": 0,
            "chunks": []
        }
    )

    answer = rag_service.answer_question("What is FastAPI?")

    assert answer == (
        "I could not find relevant information in the uploaded documents."
    )
