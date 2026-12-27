documents = [
    "Python is widely used for backend development.",
    "FastAPI helps developers build REST APIs.",
    "Employees are entitled to annual leave.",
    "SQL databases store and manage structured data.",
    "Machine learning models learn patterns from data."
]

query = "Which technology can I use to build server-side applications?"

print("User Query:", query)

print("\nAvailable Document Chunks:")

for index, document in enumerate(documents):
    print(f"Chunk {index + 1}: {document}")

from sentence_transformers import SentenceTransformer

# Load the embedding model
model = SentenceTransformer("all-MiniLM-L6-v2")

# Convert document chunks into embeddings
document_embeddings = model.encode(documents)

print("\nDocument Embeddings Generated Successfully!")

print("Embedding Shape:", document_embeddings.shape)

# Convert user query into an embedding
query_embedding = model.encode(query)

print("\nQuery Embedding Generated Successfully!")

print("Query Embedding Shape:", query_embedding.shape)

from sentence_transformers import util

# Calculate similarity between query and document embeddings
similarity_scores = util.cos_sim(
    query_embedding,
    document_embeddings
)

print("\nSimilarity Scores:")

for index, score in enumerate(similarity_scores[0]):
    print(f"Chunk {index + 1}: {score.item():.4f}")

# Retrieve the top 2 most relevant chunks
top_k = 2

top_results = similarity_scores[0].topk(k=top_k)

print("\nTop 2 Relevant Document Chunks:")

for score, index in zip(
    top_results.values,
    top_results.indices
):
    print(f"\nSimilarity Score: {score.item():.4f}")
    print(f"Document: {documents[index.item()]}")