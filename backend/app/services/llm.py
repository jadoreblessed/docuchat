import ollama
from app.models import SourceChunk
from app.services.ingestion import OLLAMA_HOST

CHAT_MODEL = "llama3.2"  # change to any model you have pulled in Ollama

SYSTEM_PROMPT = """You are a helpful assistant that answers questions strictly based on 
the provided document excerpts. If the answer is not contained in the excerpts, say 
"I don't have enough information in the provided documents to answer this question."
Always be concise and cite which page the information comes from."""


def build_context(sources: list[SourceChunk]) -> str:
    parts = []
    for i, src in enumerate(sources, 1):
        parts.append(f"[Excerpt {i} | {src.document} | page {src.page}]\n{src.text}")
    return "\n\n---\n\n".join(parts)


def generate_answer(question: str, sources: list[SourceChunk]) -> str:
    """Send question + retrieved context to Ollama and return the answer."""
    context = build_context(sources)

    user_message = f"""Answer the following question based only on the excerpts below.

EXCERPTS:
{context}

QUESTION: {question}"""

    response = ollama.Client(host=OLLAMA_HOST).chat(
        model=CHAT_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
    )

    return response["message"]["content"]
