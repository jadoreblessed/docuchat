import ollama
from app.db import get_collection
from app.models import SourceChunk
from app.services.ingestion import EMBED_MODEL, OLLAMA_HOST

TOP_K = 5  # number of chunks to retrieve


def retrieve(question: str, document_id: str | None = None) -> list[SourceChunk]:
    """
    Embed the question and find the most relevant chunks.
    Optionally filter by document_id.
    """
    collection = get_collection()

    # Embed the question with the same model used during ingestion
    response = ollama.Client(host=OLLAMA_HOST).embeddings(model=EMBED_MODEL, prompt=question)
    query_embedding = response["embedding"]

    # Build optional filter
    where = {"document_id": document_id} if document_id else None

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=TOP_K,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    sources = []
    docs = results["documents"][0]
    metas = results["metadatas"][0]

    for doc, meta in zip(docs, metas):
        sources.append(
            SourceChunk(
                text=doc,
                document=meta.get("filename", "unknown"),
                page=meta.get("page", 0),
            )
        )

    return sources
