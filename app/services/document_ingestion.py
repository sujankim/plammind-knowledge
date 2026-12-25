import asyncio
import logging
from pathlib import Path
from uuid import uuid4

from sqlalchemy.orm import Session

from app.chunking.splitter import ChunkingStrategy, chunk_text
from app.clients.gemini_client import (
    create_gemini_client,
    generate_embeddings,
)
from app.clients.pinecone_client import create_pinecone_client
from app.core.config import get_settings
from app.models.document import Document
from app.services.text_extraction import extract_text


logger = logging.getLogger(__name__)

# Usage guardrails for the free-tier development setup.
MAX_CHUNKS_PER_DOCUMENT = 30
EMBEDDING_BATCH_SIZE = 10


async def delete_document_vectors(document_id: str) -> None:
    """Delete all Pinecone records belonging to a document."""

    settings = get_settings()

    async with create_pinecone_client() as pinecone:
        index = await pinecone.index(
            name=settings.pinecone_index_name
        )

        async with index:
            await index.documents.delete(
                namespace=settings.pinecone_namespace,
                filter={"document_id": {"$eq": document_id}},
            )


async def ingest_document(
    db: Session,
    filename: str,
    file_content: bytes,
    strategy: ChunkingStrategy,
) -> Document:
    """Extract, chunk, embed and store an uploaded document."""

    settings = get_settings()

    if not file_content:
        raise ValueError("Uploaded file is empty.")

    if len(file_content) > settings.max_upload_size_bytes:
        raise ValueError("File exceeds the maximum upload size.")

    file_type = Path(filename).suffix.lower().lstrip(".")

    if file_type not in ("pdf", "txt"):
        raise ValueError("Only PDF and TXT files are supported.")

    # 1. Extract document text.
    text, total_pages = extract_text(file_content, file_type)

    # 2. Split text using the selected strategy.
    chunks = chunk_text(text, strategy)

    if not chunks:
        raise ValueError("No text chunks were generated.")

    # Limit embedding usage during development.
    if len(chunks) > MAX_CHUNKS_PER_DOCUMENT:
        raise ValueError(
            f"Document generates {len(chunks)} chunks. "
            f"The current limit is {MAX_CHUNKS_PER_DOCUMENT}."
        )

    document_id = uuid4()
    document_id_str = str(document_id)

    # 3. Create a processing record in PostgreSQL.
    document = Document(
        id=document_id,
        filename=filename,
        file_type=file_type,
        file_size_bytes=len(file_content),
        chunking_strategy=strategy,
        chunk_size=1000,
        chunk_overlap=150,
        embedding_model=settings.embedding_model,
        embedding_dimensions=settings.embedding_dimensions,
        pinecone_namespace=settings.pinecone_namespace,
        total_pages=total_pages,
        total_chunks=0,
        status="PROCESSING",
    )

    db.add(document)
    db.commit()

    gemini_client = None
    vector_ids = [
        f"{document_id_str}#chunk_{index:04d}"
        for index in range(len(chunks))
    ]

    try:
        # 4. Generate embeddings in small batches.
        gemini_client = create_gemini_client()

        embeddings: list[list[float]] = []

        for start in range(0, len(chunks), EMBEDDING_BATCH_SIZE):
            batch = chunks[start : start + EMBEDDING_BATCH_SIZE]

            batch_embeddings = await generate_embeddings(
                gemini_client,
                batch,
                task_type="RETRIEVAL_DOCUMENT",
            )

            embeddings.extend(batch_embeddings)

        # 5. Prepare Pinecone records.
        records = [
            {
                "_id": vector_ids[index],
                "embedding": embeddings[index],
                "chunk_text": chunks[index],
                "document_id": document_id_str,
                "filename": filename,
                "chunk_index": index,
            }
            for index in range(len(chunks))
        ]

        # 6. Store records in Pinecone.
        async with create_pinecone_client() as pinecone:
            index = await pinecone.index(
                name=settings.pinecone_index_name
            )

            async with index:
                await index.documents.upsert(
                    namespace=settings.pinecone_namespace,
                    documents=records,
                )

        # 7. Mark the document as successfully processed.
        document.total_chunks = len(chunks)
        document.status = "COMPLETED"
        document.error_message = None

        db.commit()
        db.refresh(document)

        return document

    except Exception as exc:
        logger.exception("Document ingestion failed.")

        # Best-effort cleanup of partially uploaded vectors.
        try:
            await delete_document_vectors(document_id_str)
        except Exception:
            logger.exception("Pinecone cleanup failed.")

        # Save the failed processing status.
        db.rollback()

        failed_document = db.get(Document, document_id)

        if failed_document:
            failed_document.status = "FAILED"
            failed_document.error_message = str(exc)[:1000]
            db.commit()

        raise RuntimeError(
            "Document ingestion failed. Check the application logs."
        ) from exc

    finally:
        if gemini_client is not None:
            await gemini_client.aio.aclose()
            gemini_client.close()