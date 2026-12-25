from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Document(Base):
    """Database model for uploaded documents."""

    __tablename__ = "documents"

    __table_args__ = (
        CheckConstraint("file_size_bytes > 0", name="ck_document_file_size"),
        CheckConstraint("chunk_size > 0", name="ck_document_chunk_size"),
        CheckConstraint(
            "chunk_overlap >= 0 AND chunk_overlap < chunk_size",
            name="ck_document_chunk_overlap",
        ),
        CheckConstraint(
            "embedding_dimensions > 0",
            name="ck_document_embedding_dimensions",
        ),
        CheckConstraint("total_chunks >= 0", name="ck_document_total_chunks"),
        CheckConstraint(
            "file_type IN ('pdf', 'txt')",
            name="ck_document_file_type",
        ),
        CheckConstraint(
            "chunking_strategy IN ('fixed', 'recursive')",
            name="ck_document_chunking_strategy",
        ),
        CheckConstraint(
            "status IN ('PENDING', 'PROCESSING', 'COMPLETED', 'FAILED')",
            name="ck_document_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid4,
    )

    filename: Mapped[str] = mapped_column(String(255), nullable=False)

    file_type: Mapped[str] = mapped_column(String(10), nullable=False)

    file_size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)

    chunking_strategy: Mapped[str] = mapped_column(String(20), nullable=False)

    chunk_size: Mapped[int] = mapped_column(Integer, nullable=False)

    chunk_overlap: Mapped[int] = mapped_column(Integer, nullable=False)

    embedding_model: Mapped[str] = mapped_column(String(100), nullable=False)

    embedding_dimensions: Mapped[int] = mapped_column(Integer, nullable=False)

    pinecone_namespace: Mapped[str] = mapped_column(
        String(100),
        default="default",
        nullable=False,
    )

    total_pages: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    total_chunks: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="PENDING",
        nullable=False,
    )

    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )