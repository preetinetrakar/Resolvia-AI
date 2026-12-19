
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter


PROJECT_ROOT = Path(__file__).resolve().parents[2]
POLICY_FOLDER = PROJECT_ROOT / "data" / "policies"


def load_policy_documents():
    """Load all text policy documents."""

    if not POLICY_FOLDER.exists():
        raise FileNotFoundError(
            f"Policy folder not found: {POLICY_FOLDER}"
        )

    documents = []

    for file_path in sorted(POLICY_FOLDER.glob("*.txt")):
        content = file_path.read_text(encoding="utf-8")

        if content.strip():
            documents.append({
                "content": content,
                "source": file_path.name
            })

    if not documents:
        raise ValueError("No policy documents found.")

    return documents


def split_policy_documents(
    chunk_size=500,
    chunk_overlap=100
):
    """Split policy documents into smaller text chunks."""

    documents = load_policy_documents()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""]
    )

    chunks = []

    for document in documents:
        text_chunks = splitter.split_text(document["content"])

        for index, chunk in enumerate(text_chunks):
            chunks.append({
                "content": chunk,
                "source": document["source"],
                "chunk_id": index
            })

    return chunks
