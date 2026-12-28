
from unittest.mock import Mock, patch
from types import SimpleNamespace

from app.services.llm_service import generate_answer


def test_generate_answer_with_mock_response(monkeypatch):

    monkeypatch.setenv(
        "ANTHROPIC_API_KEY",
        "test-api-key"
    )

    fake_response = SimpleNamespace(
        content=[
            SimpleNamespace(
                type="text",
                text="FastAPI is a modern Python web framework."
            )
        ],
        stop_reason="end_turn"
    )

    mock_client = SimpleNamespace(
        messages=SimpleNamespace(
            create=Mock(return_value=fake_response)
        )
    )

    with patch(
        "app.services.llm_service.Anthropic",
        return_value=mock_client
    ) as mock_anthropic:

        answer = generate_answer(
            "Explain FastAPI in two sentences."
        )

        assert answer == "FastAPI is a modern Python web framework."

        mock_anthropic.assert_called_once_with(
            api_key="test-api-key"
        )

        mock_client.messages.create.assert_called_once()

    print("Mock Claude response:", answer)
    print("Test passed successfully!")


    