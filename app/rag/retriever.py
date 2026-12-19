
from app.rag.vector_store import (
    get_embedding_model,
    get_vector_collection
)


def retrieve_policy(query: str, top_k: int = 2):
    """
    Retrieve the most relevant policy chunks
    for a customer's question.
    """

    if not query or not query.strip():
        raise ValueError("Search query cannot be empty.")

    collection = get_vector_collection()

    total_chunks = collection.count()

    if total_chunks == 0:
        raise ValueError(
            "Policy vector store is empty. Build it first."
        )

    model = get_embedding_model()

    query_embedding = model.encode(
        [query],
        convert_to_numpy=True
    ).tolist()

    results = collection.query(
        query_embeddings=query_embedding,
        n_results=min(top_k, total_chunks),
        include=["documents", "metadatas", "distances"]
    )

    retrieved_chunks = []

    for index, document in enumerate(results["documents"][0]):
        metadata = results["metadatas"][0][index]
        distance = results["distances"][0][index]

        retrieved_chunks.append({
            "content": document,
            "source": metadata["source"],
            "chunk_id": metadata["chunk_id"],
            "distance": distance
        })

    return retrieved_chunks
