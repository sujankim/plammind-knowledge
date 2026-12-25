\# Palm Mind AI — Document-Based RAG Backend



A document-based conversational AI backend built with FastAPI, Google Gemini,

Pinecone, PostgreSQL, and Redis.



The application allows users to upload PDF and TXT documents, retrieve relevant

document content through vector search, ask contextual questions, and request

interview bookings through a conversational interface.



\## Features



\### 1. Document Ingestion

\- Upload PDF and TXT documents through a REST API.

\- Extract text from uploaded files.

\- Support fixed-size and recursive chunking strategies.

\- Generate document embeddings using Google Gemini.

\- Store document chunks and embeddings in Pinecone.

\- Store document metadata and ingestion status in PostgreSQL.



\### 2. Conversational RAG

\- Retrieve relevant document chunks using Pinecone.

\- Generate answers using Google Gemini.

\- Build custom prompts using retrieved context and conversation history.

\- Return source information alongside generated answers.

\- Support follow-up questions using Redis conversation memory.



\### 3. Interview Booking

\- Detect interview booking requests in chat messages.

\- Extract candidate details using Gemini structured output.

\- Collect missing information across multiple messages.

\- Validate candidate information and interview dates.

\- Store interview booking requests in PostgreSQL.

\- Return booking details through the chat API.



\## Technology Stack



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



\## Architecture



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

│   ├── gemini\_client.py

│   └── pinecone\_client.py

├── core/

│   └── config.py

├── db/

│   ├── base.py

│   ├── init\_db.py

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

&#x20;   ├── text\_extraction.py

&#x20;   ├── document\_ingestion.py

&#x20;   ├── retrieval.py

&#x20;   ├── chat\_memory.py

&#x20;   ├── rag\_service.py

&#x20;   ├── booking\_extraction.py

&#x20;   ├── booking\_service.py

&#x20;   └── booking\_workflow.py



tests/

compose.yaml

pyproject.toml

requirements-lock.txt

.env.example

README.md

