
def chunk_text(text: str, chunk_size: int, overlap: int) -> list[str]:
    """
    Split text into smaller chunks with overlapping content.

    Args:
        text: The input text.
        chunk_size: Maximum characters per chunk.
        overlap: Number of characters repeated between chunks.

    Returns:
        A list of text chunks.
    """

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if overlap < 0:
        raise ValueError("overlap cannot be negative")

    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []
    start = 0

    
    while start < len(text):
        end = start + chunk_size

        chunk = text[start:end]
        chunks.append(chunk)

        # Stop when the end of the text is reached.
        if end >= len(text):
            break

        start += chunk_size - overlap
    return chunks



import re


def chunk_text_by_separators(
    text: str,
    chunk_size: int,
    overlap: int
) -> list[str]:
    """Split text at sentence boundaries with sentence overlap."""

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

        # A sentence larger than the limit needs character-based splitting.
        if len(sentence) > chunk_size:
            if current_sentences:
                chunks.append(" ".join(current_sentences))
                current_sentences = []

            chunks.extend(chunk_text(sentence, chunk_size, overlap))
            continue

        candidate = " ".join(current_sentences + [sentence])

        if len(candidate) <= chunk_size:
            current_sentences.append(sentence)
            continue

        # Save the current chunk.
        if current_sentences:
            chunks.append(" ".join(current_sentences))

        # Select previous complete sentences for overlap.
        overlap_sentences = []

        for previous in reversed(current_sentences):
            possible = [previous] + overlap_sentences

            if len(" ".join(possible)) <= overlap:
                overlap_sentences = possible
            else:
                break

        overlap_sentences.reverse()

        # Start the next chunk with the overlap.
        next_sentences = overlap_sentences + [sentence]

        if len(" ".join(next_sentences)) <= chunk_size:
            current_sentences = next_sentences
        else:
            current_sentences = [sentence]

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks
