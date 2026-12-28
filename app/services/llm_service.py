
import os

from dotenv import load_dotenv
from anthropic import Anthropic, APIError


load_dotenv()


def generate_answer(prompt: str) -> str:

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    api_key = os.getenv("ANTHROPIC_API_KEY")

    if not api_key:
        raise RuntimeError(
            "ANTHROPIC_API_KEY is not configured."
        )

    client = Anthropic(api_key=api_key)

    try:
        response = client.messages.create(
            model="claude-sonnet-5-5",
            max_tokens=500,
            messages=[
                {
                    "role": "user",
                    "content": prompt.strip()
                }
            ]
        )

    except APIError as error:
        raise RuntimeError(
            f"Claude API request failed: {error.message}"
        ) from error

    for block in response.content:
        if block.type == "text":
            return block.text

    raise RuntimeError(
        "Claude returned no text response."
    )
