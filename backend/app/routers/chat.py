from fastapi import APIRouter, HTTPException

from app.models import ChatRequest, ChatResponse
from app.services.retrieval import retrieve
from app.services.llm import generate_answer

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Ask a question against uploaded documents."""

    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    # 1. Retrieve relevant chunks from vector DB
    sources = retrieve(request.question, document_id=request.document_id)

    if not sources:
        raise HTTPException(
            status_code=404,
            detail="No documents found. Please upload a document first.",
        )

    # 2. Generate answer using LLM + retrieved context
    answer = generate_answer(request.question, sources)

    return ChatResponse(answer=answer, sources=sources)
