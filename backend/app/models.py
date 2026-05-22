from pydantic import BaseModel


class DocumentUploadResponse(BaseModel):
    document_id: str
    filename: str
    chunks_count: int
    message: str


class ChatRequest(BaseModel):
    question: str
    document_id: str | None = None  # None = search across all docs


class SourceChunk(BaseModel):
    text: str
    document: str
    page: int


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
