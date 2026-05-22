import uuid
from pathlib import Path

import ollama
from pypdf import PdfReader

from app.db import get_collection

# Ollama model for embeddings — small and fast
OLLAMA_HOST = "http://ollama:11434"
EMBED_MODEL = "nomic-embed-text"
CHUNK_SIZE = 500      # characters per chunk
CHUNK_OVERLAP = 100   # overlap between chunks to preserve context


def _extract_text_from_pdf(file_bytes: bytes) -> list[tuple[str, int]]:
    """Return list of (text, page_number) tuples."""
    import io
    reader = PdfReader(io.BytesIO(file_bytes))
    pages = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        if text.strip():
            pages.append((text, i + 1))
    return pages


def _chunk_text(text: str, page: int) -> list[dict]:
    """Split text into overlapping chunks."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + CHUNK_SIZE
        chunk_text = text[start:end].strip()
        if chunk_text:
            chunks.append({"text": chunk_text, "page": page})
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def _embed(texts: list[str]) -> list[list[float]]:
    """Get embeddings from Ollama."""
    embeddings = []
    for text in texts:
        response = ollama.Client(host=OLLAMA_HOST).embeddings(model=EMBED_MODEL, prompt=text)
        embeddings.append(response["embedding"])
    return embeddings


def ingest_document(file_bytes: bytes, filename: str) -> tuple[str, int]:
    """
    Process a PDF and store chunks in ChromaDB.
    Returns (document_id, total_chunks).
    """
    document_id = str(uuid.uuid4())
    collection = get_collection()

    # 1. Extract text per page
    pages = _extract_text_from_pdf(file_bytes)
    if not pages:
        raise ValueError("No text found in PDF. Is it a scanned image?")

    # 2. Chunk all pages
    all_chunks = []
    for text, page_num in pages:
        all_chunks.extend(_chunk_text(text, page_num))

    if not all_chunks:
        raise ValueError("Document produced no chunks after splitting.")

    # 3. Embed chunks
    texts = [c["text"] for c in all_chunks]
    embeddings = _embed(texts)

    # 4. Store in ChromaDB
    collection.add(
        ids=[f"{document_id}_{i}" for i in range(len(all_chunks))],
        embeddings=embeddings,
        documents=texts,
        metadatas=[
            {"document_id": document_id, "filename": filename, "page": c["page"]}
            for c in all_chunks
        ],
    )

    return document_id, len(all_chunks)
