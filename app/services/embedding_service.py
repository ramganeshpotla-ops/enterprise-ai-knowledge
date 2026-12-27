from sentence_transformers import SentenceTransformer

# Load the embedding model
embedding_model = SentenceTransformer("all-MiniLM-L6-v2")


def generate_embedding(text: str) -> list[float]:
    """
    Convert text into a numerical embedding vector.
    """

    embedding = embedding_model.encode(text)

    return embedding.tolist()