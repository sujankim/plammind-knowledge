
from pathlib import Path
from typing import Annotated, Literal, cast

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)
from sqlalchemy.orm import Session

from app.chunking.splitter import ChunkingStrategy
from app.core.config import get_settings
from app.db.session import get_db
from app.models.document import Document
from app.schemas.document import DocumentIngestionResponse
from app.services.document_ingestion import ingest_document

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "/ingest",
    response_model=DocumentIngestionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_document(
    file: Annotated[UploadFile, File(description="PDF or TXT document")],
    chunking_strategy: Annotated[
        ChunkingStrategy,
        Form(description="Select fixed or recursive chunking"),
    ],
    db: Annotated[Session, Depends(get_db)],
) -> DocumentIngestionResponse:
    """Upload and ingest a PDF or TXT document."""

    settings = get_settings()

    try:
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required.",
            )

        filename = Path(file.filename).name
        file_type = Path(filename).suffix.lower().lstrip(".")

        if file_type not in ("pdf", "txt"):
            raise HTTPException(
                status_code=415,
                detail="Only PDF and TXT files are supported.",
            )

        # Read at most the configured limit plus one byte.
        content = await file.read(settings.max_upload_size_bytes + 1)

        if len(content) > settings.max_upload_size_bytes:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the maximum upload size of 20 MB.",
            )

        document: Document = await ingest_document(
            db=db,
            filename=filename,
            file_content=content,
            strategy=chunking_strategy,
        )

        return DocumentIngestionResponse(
            document_id=document.id,
            filename=document.filename,
            file_type=cast(
                Literal["pdf", "txt"],
                document.file_type,
            ),
            status=cast(
                Literal["PENDING", "PROCESSING", "COMPLETED", "FAILED"],
                document.status,
            ),
            chunking_strategy=cast(
                Literal["fixed", "recursive"],
                document.chunking_strategy,
            ),
            total_pages=document.total_pages,
            total_chunks=document.total_chunks,
            embedding_model=document.embedding_model,
            embedding_dimensions=document.embedding_dimensions,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc

    except RuntimeError as exc:
        raise HTTPException(
            status_code=500,
            detail="Document ingestion failed. Check application logs.",
        ) from exc

    finally:
        await file.close()
