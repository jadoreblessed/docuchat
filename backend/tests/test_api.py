"""
Unit/integration tests for the DocuChat API.
Run with: pytest backend/tests/ -v
"""
import io
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


# ── Health ────────────────────────────────────────────────────────────────────

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ── Upload ────────────────────────────────────────────────────────────────────

def test_upload_wrong_content_type():
    """Non-PDF files must be rejected with 415."""
    response = client.post(
        "/documents/upload",
        files={"file": ("test.txt", b"hello world", "text/plain")},
    )
    assert response.status_code == 415


def test_upload_pdf_success():
    """A valid PDF should be processed and return document metadata."""
    mock_doc_id = "test-uuid-1234"
    mock_chunks = 10

    with patch("app.routers.documents.ingest_document", return_value=(mock_doc_id, mock_chunks)):
        # Minimal valid PDF bytes (just enough to pass content-type check)
        fake_pdf = b"%PDF-1.4 fake content"
        response = client.post(
            "/documents/upload",
            files={"file": ("report.pdf", fake_pdf, "application/pdf")},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["document_id"] == mock_doc_id
    assert data["chunks_count"] == mock_chunks
    assert data["filename"] == "report.pdf"


def test_upload_empty_pdf():
    """PDF with no extractable text should return 422."""
    with patch("app.routers.documents.ingest_document", side_effect=ValueError("No text found")):
        response = client.post(
            "/documents/upload",
            files={"file": ("empty.pdf", b"%PDF-1.4", "application/pdf")},
        )
    assert response.status_code == 422


# ── Chat ──────────────────────────────────────────────────────────────────────

def test_chat_empty_question():
    """Empty question must return 400."""
    response = client.post("/chat/", json={"question": "   ", "document_id": None})
    assert response.status_code == 400


def test_chat_no_documents():
    """If retrieval returns nothing, return 404."""
    with patch("app.routers.chat.retrieve", return_value=[]):
        response = client.post("/chat/", json={"question": "What is this document about?"})
    assert response.status_code == 404


def test_chat_success():
    """Happy path: question → sources → answer."""
    from app.models import SourceChunk

    mock_sources = [SourceChunk(text="X5 Tech is great.", document="doc.pdf", page=1)]
    mock_answer = "X5 Tech is an IT company."

    with patch("app.routers.chat.retrieve", return_value=mock_sources), \
         patch("app.routers.chat.generate_answer", return_value=mock_answer):

        response = client.post("/chat/", json={"question": "What is the main topic?"})

    assert response.status_code == 200
    data = response.json()
    assert data["answer"] == mock_answer
    assert len(data["sources"]) == 1
    assert data["sources"][0]["document"] == "doc.pdf"
