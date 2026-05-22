import chromadb
from chromadb.config import Settings

# Persist data to disk so documents survive container restarts
_client: chromadb.ClientAPI | None = None


def get_client() -> chromadb.ClientAPI:
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(
            path="/data/chroma",
            settings=Settings(anonymized_telemetry=False),
        )
    return _client


def get_collection(name: str = "documents") -> chromadb.Collection:
    client = get_client()
    # get_or_create — safe to call multiple times
    return client.get_or_create_collection(
        name=name,
        metadata={"hnsw:space": "cosine"},  # cosine similarity for text
    )
