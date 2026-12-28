
from app.services.retrieval_service import retrieve_relevant_chunks
from app.services.llm_service import generate_answer


def answer_question(query: str, top_k: int = 5) -> str:

    if not query or not query.strip():
        raise ValueError("Question cannot be empty.")

    retrieval_result = retrieve_relevant_chunks(
        query=query.strip(),
        top_k=top_k
    )

    chunks = retrieval_result["chunks"]

    if not chunks:
        return "I could not find relevant information in the uploaded documents."

    context = "\n\n".join(
        chunk["content"] for chunk in chunks
    )

    prompt = f"""
You are an Enterprise AI Knowledge Assistant.

Answer the user's question using only the context provided below.

If the answer is not available in the context, clearly say that
the uploaded documents do not contain enough information.

Context:
{context}

User Question:
{query}

Answer:
"""

    return generate_answer(prompt)
