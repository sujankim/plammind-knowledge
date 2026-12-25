from typing import Literal
from uuid import UUID

from pydantic import BaseModel


class DocumentIngestionResponse(BaseModel):
    """Response returned after document ingestion."""

    document_id: UUID
    filename: str
    file_type: Literal["pdf", "txt"]
    status: Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"]
    chunking_strategy: Literal["fixed", "recursive"]
    total_pages: int | None
    total_chunks: int
    embedding_model: str
    embedding_dimensions: int