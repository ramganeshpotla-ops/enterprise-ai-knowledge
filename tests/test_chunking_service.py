
import pytest

from app.services.chunking_service import (
    chunk_text,
    chunk_text_by_separators
)


def test_chunk_text_returns_multiple_chunks():
    text = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    chunks = chunk_text(
        text=text,
        chunk_size=10,
        overlap=2
    )

    assert len(chunks) == 3
    assert chunks[0] == "ABCDEFGHIJ"
    assert chunks[1] == "IJKLMNOPQR"
    assert chunks[2] == "QRSTUVWXYZ"


def test_chunk_text_with_empty_text():
    assert chunk_text("", 10, 2) == []


def test_chunk_text_with_zero_chunk_size():
    with pytest.raises(ValueError):
        chunk_text("Hello world", 0, 0)


def test_chunk_text_with_negative_overlap():
    with pytest.raises(ValueError):
        chunk_text("Hello world", 10, -1)


def test_chunk_text_with_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text("Hello world", 10, 10)


def test_chunk_text_without_overlap():
    chunks = chunk_text("ABCDEFGHIJ", 5, 0)

    assert chunks == ["ABCDE", "FGHIJ"]


def test_chunk_text_by_separators_preserves_sentences():
    text = (
        "Employees receive annual leave. "
        "Remote work is permitted. "
        "Managers approve requests."
    )

    chunks = chunk_text_by_separators(
        text=text,
        chunk_size=60,
        overlap=0
    )

    assert chunks == [
        "Employees receive annual leave. "
        "Remote work is permitted.",
        "Managers approve requests."
    ]


import re


def chunk_text_by_separators(
    text: str,
    chunk_size: int,
    overlap: int
) -> list[str]:
    """
    Split text at sentence boundaries while preserving
    previous sentences as overlap between chunks.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())

    chunks = []
    current_sentences = []

    for sentence in sentences:
        if not sentence:
            continue

        # Handle a sentence larger than the chunk limit.
        if len(sentence) > chunk_size:
            if current_sentences:
                chunks.append(" ".join(current_sentences))
                current_sentences = []

            chunks.extend(
                chunk_text(sentence, chunk_size, overlap)
            )
            continue

        candidate = " ".join(current_sentences + [sentence])

        if len(candidate) <= chunk_size:
            current_sentences.append(sentence)

        else:
            # Save the completed chunk.
            if current_sentences:
                chunks.append(" ".join(current_sentences))

            # Carry previous complete sentences into the next chunk.
            overlap_sentences = []

            for previous in reversed(current_sentences):
                possible_overlap = (
                    [previous] + overlap_sentences
                )

                overlap_text = " ".join(possible_overlap)

                if len(overlap_text) <= overlap:
                    overlap_sentences = possible_overlap
                else:
                    break

            overlap_sentences.reverse()

            # Don't retain overlap if it cannot fit with this sentence.
            next_chunk = " ".join(
                overlap_sentences + [sentence]
            )

            if len(next_chunk) <= chunk_size:
                current_sentences = (
                    overlap_sentences + [sentence]
                )
            else:
                current_sentences = [sentence]

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks
def test_chunk_text_by_separators_handles_long_sentence():
    text = "ABCDEFGHIJKLMNO"

    chunks = chunk_text_by_separators(
        text=text,
        chunk_size=10,
        overlap=2
    )

    assert chunks == [
        "ABCDEFGHIJ",
        "IJKLMNO"
    ]

def test_chunk_text_by_separators_preserves_overlap():
    text = (
        "Alpha sentence. "
        "Bravo sentence. "
        "Charlie sentence."
    )

    chunks = chunk_text_by_separators(
        text=text,
        chunk_size=40,
        overlap=15
    )

    assert chunks == [
        "Alpha sentence. Bravo sentence.",
        "Bravo sentence. Charlie sentence."
    ]