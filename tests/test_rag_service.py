

from types import SimpleNamespace

import pytest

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

    # Mock SQLite document lookup
    mock_document = SimpleNamespace(
        id="doc-1",
        title="AI Engineer Notes",
        filename="ai_engineer_notes.pdf"
    )

    mock_db = SimpleNamespace(
        get=lambda model, document_id: mock_document
    )

    # Mock Claude response
    def mock_generate_answer(prompt):
        assert "FastAPI is a modern Python web framework." in prompt
        assert "What is FastAPI?" in prompt
        assert "[Source 1]" in prompt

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

    result = rag_service.answer_question(
        query="What is FastAPI?",
        db=mock_db,
        top_k=1
    )

    assert result["answer"] == (
        "FastAPI is a modern Python web framework."
    )

    assert result["sources"] == [
        {
            "document_id": "doc-1",
            "title": "AI Engineer Notes",
            "filename": "ai_engineer_notes.pdf",
            "chunk_index": 0
        }
    ]


def test_answer_question_rejects_empty_query():

    with pytest.raises(ValueError):
        rag_service.answer_question(
            query="   ",
            db=None
        )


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

    result = rag_service.answer_question(
        query="What is FastAPI?",
        db=None
    )

    assert result == {
        "answer": (
            "I could not find relevant information "
            "in the uploaded documents."
        ),
        "sources": []
    }


def test_answer_question_when_document_not_found(monkeypatch):

    monkeypatch.setattr(
        rag_service,
        "retrieve_relevant_chunks",
        lambda query, top_k: {
            "query": query,
            "total_results": 1,
            "chunks": [
                {
                    "chunk_id": "chunk-1",
                    "document_id": "deleted-doc",
                    "chunk_index": 0,
                    "content": "FastAPI is a Python framework.",
                    "distance": 0.25
                }
            ]
        }
    )

    mock_db = SimpleNamespace(
        get=lambda model, document_id: None
    )

    result = rag_service.answer_question(
        query="What is FastAPI?",
        db=mock_db
    )

    assert result["sources"] == []
    assert "could not be matched" in result["answer"]

