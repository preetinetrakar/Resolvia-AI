
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer

from app.rag.document_loader import split_policy_documents


PROJECT_ROOT = Path(__file__).resolve().parents[2]

VECTOR_DB_PATH = PROJECT_ROOT / "data" / "chroma_db"

COLLECTION_NAME = "resolvia_policies"

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"


def get_embedding_model():
    """Load the local Sentence Transformers model."""

    return SentenceTransformer(EMBEDDING_MODEL_NAME)


def get_vector_collection():
    """Connect to the persistent ChromaDB collection."""

    client = chromadb.PersistentClient(
        path=str(VECTOR_DB_PATH)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    return collection


def build_vector_store():
    """Convert policy chunks into embeddings and store them."""

    chunks = split_policy_documents()

    model = get_embedding_model()
    collection = get_vector_collection()

    # Remove older chunks from the same sources before rebuilding.
    sources = list({chunk["source"] for chunk in chunks})

    for source in sources:
        collection.delete(
            where={"source": source}
        )

    texts = [chunk["content"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        show_progress_bar=True
    ).tolist()

    ids = [
        f"{chunk['source']}_{chunk['chunk_id']}"
        for chunk in chunks
    ]

    metadatas = [
        {
            "source": chunk["source"],
            "chunk_id": chunk["chunk_id"]
        }
        for chunk in chunks
    ]

    collection.upsert(
        ids=ids,
        documents=texts,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "success": True,
        "documents_stored": len(chunks),
        "collection_name": COLLECTION_NAME,
        "database_path": str(VECTOR_DB_PATH)
    }
