# DocuChat 🗂️

A RAG (Retrieval-Augmented Generation) chatbot that lets you upload PDF documents and ask questions about them. Built with FastAPI, ChromaDB, and Ollama — fully local, no external API keys required.

![CI](https://github.com/jadoreblessed/docuchat/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.12-blue)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Demo

```
$ docker compose up

→ Frontend:  http://localhost:3000
→ API docs:  http://localhost:8000/docs
```

1. Open the UI, upload a PDF
2. Ask a question — get an answer with page references

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                        USER                             │
└────────────────────┬────────────────────────────────────┘
                     │
          ┌──────────▼──────────┐
          │   Frontend (nginx)  │  HTML + Vanilla JS
          └──────────┬──────────┘
                     │ HTTP
          ┌──────────▼──────────┐
          │   FastAPI Backend   │
          │                     │
          │  POST /documents/   │  ─── ingest flow ───►  ┌──────────────┐
          │       upload        │                         │   pypdf      │
          │                     │                         │  (parse PDF) │
          │  POST /chat/        │  ─── query flow  ───►  └──────┬───────┘
          └─────────────────────┘                               │ chunks
                     │                                          ▼
                     │                                  ┌──────────────┐
                     │                                  │   Ollama     │
                     │                                  │ nomic-embed  │
                     │                                  │  (embed)     │
                     │                                  └──────┬───────┘
                     │                                         │ vectors
                     │                                         ▼
                     │                                  ┌──────────────┐
                     │◄────── top-5 chunks ─────────────│  ChromaDB    │
                     │                                  │ (vector store│
                     │                                  │  on disk)    │
                     │                                  └──────────────┘
                     │ question + context
                     ▼
          ┌─────────────────────┐
          │       Ollama        │
          │    llama3.2 (LLM)   │
          └─────────────────────┘
                     │ answer
                     ▼
                  USER 🙂
```

### Two flows

**Ingestion** (when you upload a PDF):
1. `pypdf` extracts text page by page
2. Text is split into overlapping 500-char chunks (100-char overlap to preserve context across boundaries)
3. Each chunk is embedded via `nomic-embed-text` running in Ollama
4. Embeddings + metadata (filename, page number) are stored in ChromaDB

**Query** (when you ask a question):
1. The question is embedded with the same model
2. ChromaDB returns the 5 most similar chunks (cosine similarity)
3. Chunks are packed into a prompt with a strict system instruction
4. `llama3.2` generates an answer grounded in the retrieved context
5. Sources (document name + page) are returned alongside the answer

---

## Tech Stack

| Layer | Tool | Why |
|---|---|---|
| API | FastAPI | Async, auto-docs via OpenAPI, Pydantic validation |
| Vector DB | ChromaDB | Embedded, no separate service needed, persists to disk |
| Embeddings | nomic-embed-text (Ollama) | Fast, local, 768-dim, great for English and Russian |
| LLM | llama3.2 (Ollama) | Local, free, good instruction-following |
| PDF parsing | pypdf | Lightweight, pure Python |
| Frontend | Vanilla JS + nginx | No framework overhead for a simple UI |
| Tests | pytest + Playwright | Unit coverage for API, e2e coverage for UI flows |
| CI | GitHub Actions | Lint + tests on every PR |
| Infra | Docker Compose | One command to run everything |

### Key design decisions

**Why ChromaDB instead of pgvector or Pinecone?**
ChromaDB runs embedded inside the Python process — no extra container, no connection string, data persists to a mounted volume. For a project of this scale it's the right tradeoff: simple setup, fast queries, easy to swap out later if needed.

**Why overlapping chunks?**
A 500-char chunk with 100-char overlap means sentences at chunk boundaries aren't cut off and lost. Without overlap, a key sentence split between two chunks would be missed by vector search.

**Why a strict system prompt?**
The LLM is instructed to answer *only* from the provided excerpts. This prevents hallucination — if the answer isn't in the document, the model says so instead of making something up.

**Why nomic-embed-text for embeddings?**
It's one of the best open-source embedding models for its size (137M params), supports long context (8192 tokens), and runs well on CPU via Ollama — no GPU required.

---

## Project Structure

```
docuchat/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, CORS, router registration
│   │   ├── models.py            # Pydantic request/response schemas
│   │   ├── db.py                # ChromaDB singleton client
│   │   ├── routers/
│   │   │   ├── documents.py     # POST /documents/upload
│   │   │   └── chat.py          # POST /chat/
│   │   └── services/
│   │       ├── ingestion.py     # PDF parsing, chunking, embedding, storage
│   │       ├── retrieval.py     # Vector search
│   │       └── llm.py           # Prompt building, Ollama chat
│   ├── tests/
│   │   └── test_api.py          # Pytest unit tests (mocked Ollama/ChromaDB)
│   ├── Dockerfile
│   ├── pytest.ini
│   └── requirements.txt
├── frontend/
│   └── index.html               # Upload UI + chat interface
├── tests_e2e/
│   └── test_chat.spec.ts        # Playwright end-to-end tests
├── .github/
│   └── workflows/
│       └── ci.yml               # pytest + ruff + docker build on every PR
├── docker-compose.yml
├── playwright.config.ts
└── .env.example
```

---

## Getting Started

### Prerequisites

- [Docker](https://docs.docker.com/get-docker/) + Docker Compose
- 8 GB RAM recommended (for running llama3.2 locally)

### Run

```bash
git clone https://github.com/jadoreblessed/docuchat.git
cd docuchat

docker compose up
```

First start will pull `nomic-embed-text` and `llama3.2` via Ollama (~2–4 GB). Subsequent starts are instant.

- **UI:** http://localhost:3000
- **API docs:** http://localhost:8000/docs
- **Health check:** http://localhost:8000/health

### Run tests

```bash
# Unit tests (no Docker needed)
cd backend
pip install -r requirements.txt
pytest -v

# E2E tests (requires running docker compose up first)
npx playwright install chromium
npx playwright test
```

---

## API Reference

### `POST /documents/upload`

Upload a PDF file.

```bash
curl -X POST http://localhost:8000/documents/upload \
  -F "file=@report.pdf"
```

```json
{
  "document_id": "3f7a1c2d-...",
  "filename": "report.pdf",
  "chunks_count": 42,
  "message": "Successfully processed 42 chunks from 'report.pdf'."
}
```

### `POST /chat/`

Ask a question.

```bash
curl -X POST http://localhost:8000/chat/ \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the main conclusions?", "document_id": "3f7a1c2d-..."}'
```

```json
{
  "answer": "According to page 4, the main conclusions are...",
  "sources": [
    { "text": "...", "document": "report.pdf", "page": 4 },
    { "text": "...", "document": "report.pdf", "page": 7 }
  ]
}
```

---

## Roadmap

- [ ] Support TXT and DOCX files
- [ ] Multi-document comparison mode
- [ ] Streaming responses via SSE
- [ ] Document management UI (list, delete)
- [ ] Docker GPU profile for faster inference

---

## License

MIT
