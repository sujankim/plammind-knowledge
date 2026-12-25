# Palm Mind AI — Document-Based RAG Backend

A document-based conversational AI backend built with FastAPI, Google Gemini,
Pinecone, PostgreSQL, and Redis.

The application allows users to upload PDF and TXT documents, retrieve relevant
document content through vector search, ask contextual questions, and request
interview bookings through a conversational interface.

## Features

### 1. Document Ingestion
- Upload PDF and TXT documents through a REST API.
- Extract text from uploaded files.
- Support fixed-size and recursive chunking strategies.
- Generate document embeddings using Google Gemini.
- Store document chunks and embeddings in Pinecone.
- Store document metadata and ingestion status in PostgreSQL.

### 2. Conversational RAG
- Retrieve relevant document chunks using Pinecone.
- Generate answers using Google Gemini.
- Build custom prompts using retrieved context and conversation history.
- Return source information alongside generated answers.
- Support follow-up questions using Redis conversation memory.

### 3. Interview Booking
- Detect interview booking requests in chat messages.
- Extract candidate details using Gemini structured output.
- Collect missing information across multiple messages.
- Validate candidate information and interview dates.
- Store interview booking requests in PostgreSQL.
- Return booking details through the chat API.

## Technology Stack

| Component | Technology |
|---|---|
| Backend API | FastAPI |
| Language | Python 3.13+ |
| LLM | Google Gemini |
| Embeddings | Gemini Embedding |
| Vector Database | Pinecone |
| Relational Database | PostgreSQL |
| Conversation Memory | Redis |
| ORM | SQLAlchemy |
| Validation | Pydantic |
| Local Services | Docker Compose |

## Architecture

The application follows a modular structure:

```text
app/
├── api/
│   └── v1/
│       └── endpoints/
│           ├── documents.py
│           └── chat.py
├── chunking/
│   └── splitter.py
├── clients/
│   ├── gemini_client.py
│   └── pinecone_client.py
├── core/
│   └── config.py
├── db/
│   ├── base.py
│   ├── init_db.py
│   ├── redis.py
│   └── session.py
├── models/
│   ├── document.py
│   └── booking.py
├── schemas/
│   ├── document.py
│   ├── chat.py
│   └── booking.py
└── services/
    ├── text_extraction.py
    ├── document_ingestion.py
    ├── retrieval.py
    ├── chat_memory.py
    ├── rag_service.py
    ├── booking_extraction.py
    ├── booking_service.py
    └── booking_workflow.py

tests/
compose.yaml
pyproject.toml
requirements-lock.txt
.env.example
README.md
```

## Prerequisites

Before running the application, install:

- Python 3.13 or later.
- Docker Desktop with Docker Compose.
- A Google Gemini API key.
- A Pinecone API key and configured Pinecone index.

## Configuration

Clone the repository:

```bash
git clone https://github.com/sujankim/plammind-knowledge.git
cd plammind-knowledge
```

Create and activate a virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```powershell
python -m pip install -e ".[dev]"
```

Create your environment file:

```powershell
Copy-Item .env.example .env
```

Update `.env` with your API keys and local database credentials.

Never commit your actual `.env` file or expose API keys.

## Environment Variables

| Variable | Description |
|---|---|
| GEMINI_API_KEY | Google Gemini API key |
| EMBEDDING_MODEL | Gemini embedding model |
| EMBEDDING_DIMENSIONS | Embedding vector dimensions |
| CHAT_MODEL | Gemini chat model |
| CHAT_MAX_OUTPUT_TOKENS | Maximum chat output tokens |
| PINECONE_API_KEY | Pinecone API key |
| PINECONE_INDEX_NAME | Pinecone index name |
| PINECONE_NAMESPACE | Pinecone namespace |
| DATABASE_URL | PostgreSQL connection URL |
| REDIS_URL | Redis connection URL |
| MAX_UPLOAD_SIZE_MB | Maximum document upload size |

See `.env.example` for the complete configuration template.

## Pinecone Setup

Create a Pinecone index configured for bring-your-own-vector embeddings.

The index must use:

- Dense vector field: `embedding`
- Dimension: `3072` (matching `EMBEDDING_DIMENSIONS`)
- Metric: `cosine`
- A serverless deployment.

The index name and namespace must match your `.env` configuration.

## Start the Local Services

Start PostgreSQL and Redis:

```powershell
docker compose up -d
```

Initialize the PostgreSQL tables:

```powershell
python -m app.db.init_db
```

## Run the Application

Start FastAPI:

```powershell
python -m uvicorn app.main:app --reload
```

Application URL:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Health endpoint:

```text
GET /health
```

## API Endpoints

### 1. Upload a Document

```text
POST /api/v1/documents/ingest
```

Content type: `multipart/form-data`

Parameters:

| Parameter | Type | Description |
|---|---|---|
| file | File | PDF or TXT document |
| strategy | Form field | `fixed` or `recursive` |

Example using PowerShell:

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/v1/documents/ingest" `
  -F "file=@tests/sample-policy.txt" `
  -F "strategy=recursive"
```

The response contains the document ID, ingestion status, chunk count,
and embedding configuration.

### 2. Conversational Chat

```text
POST /api/v1/chat
```

Request:

```json
{
  "message": "How many annual leave days do employees receive?",
  "session_id": null
}
```

The first response includes a session ID.

Use that same session ID for subsequent messages to maintain conversation
history.

Example follow-up:

```json
{
  "message": "How do I request it?",
  "session_id": "YOUR_SESSION_UUID"
}
```

The response includes:

- Session ID.
- Generated answer.
- Retrieved document sources.
- Booking information, when a booking is successfully saved.

### 3. Interview Booking

Interview booking uses the same chat endpoint:

```text
POST /api/v1/chat
```

Example conversation:

```text
Candidate:
I'd like to schedule an interview.

Assistant:
Please provide your full name, email address,
preferred interview date, and time.

Candidate:
My name is Alex Example.

Assistant:
Thanks! Please provide your email address,
preferred interview date, and time.

Candidate:
alex@example.com, December 28, 2026, at 10 AM.
```

The application extracts information using Gemini, validates the details,
and saves the booking request in PostgreSQL.

The default booking timezone is `Asia/Kathmandu`.

A successfully saved booking receives the status `REQUESTED`.
It is awaiting confirmation; the application does not automatically
confirm interview availability.

## RAG Workflow

1. Receive a user question.
2. Include previous context when the question is a follow-up.
3. Generate a query embedding using Gemini.
4. Retrieve relevant document chunks from Pinecone.
5. Construct a custom prompt using conversation history and document context.
6. Generate an answer using Gemini.
7. Return the answer and its retrieved sources.

The RAG workflow is implemented directly in the application without
using a prebuilt RetrievalQAChain.

## Conversation Memory

Redis stores user and assistant messages for each chat session.

- Maximum stored messages: 10.
- Session expiration: 1 hour.
- Follow-up questions reuse the same session ID.

## Local Development

Run the following command to view the running containers:

```powershell
docker compose ps
```

Stop local services:

```powershell
docker compose down
```

Stop services and remove their persistent volumes:

```powershell
docker compose down -v
```

**Warning:** The last command permanently removes local PostgreSQL and Redis
data stored in Docker volumes.

## Current Limitations

- Scanned PDFs without extractable text are not supported.
- Only PDF and TXT uploads are supported.
- Interview requests are saved with `REQUESTED` status; availability checking
  and automatic confirmation are not implemented.
- The application is an API backend and does not include a frontend.

## Author

Sujan Lamichhane
