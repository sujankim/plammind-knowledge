from typing import TypedDict

from app.clients.gemini_client import (
    create_gemini_client,
    generate_embeddings,
)
from app.clients.pinecone_client import create_pinecone_client
from app.core.config import get_settings


RETRIEVAL_TOP_K = 3


class RetrievedChunk(TypedDict):
    text: str
    filename: str
    document_id: str
    chunk_index: int
    score: float


async def retrieve_relevant_chunks(
    query: str,
) -> list[RetrievedChunk]:
    """Retrieve relevant document chunks from Pinecone."""

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    settings = get_settings()
    gemini = create_gemini_client()

    try:
        # 1. Convert the user's question into an embedding.
        query_embeddings = await generate_embeddings(
            gemini,
            [query],
            task_type="RETRIEVAL_QUERY",
        )

        query_vector = query_embeddings[0]

        # 2. Connect to Pinecone.
        async with create_pinecone_client() as pinecone:
            index = await pinecone.index(
                name=settings.pinecone_index_name
            )

            async with index:
                # 3. Search for the three most relevant chunks.
                results = await index.documents.search(
                    namespace=settings.pinecone_namespace,
                    top_k=RETRIEVAL_TOP_K,
                    score_by=[
                        {
                            "type": "dense_vector",
                            "fields": ["embedding"],
                            "values": query_vector,
                        }
                    ],
                    include_fields=[
                        "chunk_text",
                        "filename",
                        "document_id",
                        "chunk_index",
                    ],
                )

                # 4. Convert Pinecone results into simple Python objects.
                retrieved_chunks: list[RetrievedChunk] = []

                for match in results.matches:
                    chunk_text = getattr(match, "chunk_text", None)

                    if not isinstance(chunk_text, str) or not chunk_text:
                        continue

                    score = getattr(match, "score", None)

                    if score is None:
                        score = getattr(match, "_score", 0.0)

                    retrieved_chunks.append(
                        {
                            "text": chunk_text,
                            "filename": str(
                                getattr(match, "filename", "Unknown")
                            ),
                            "document_id": str(
                                getattr(match, "document_id", "")
                            ),
                            "chunk_index": int(
                                getattr(match, "chunk_index", 0)
                            ),
                            "score": float(score or 0.0),
                        }
                    )

                return retrieved_chunks

    finally:
        await gemini.aio.aclose()
        gemini.close()