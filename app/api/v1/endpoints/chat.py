import logging
from typing import Annotated, Literal, cast
from uuid import uuid4
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from redis.asyncio import Redis
from sqlalchemy.orm import Session

from app.db.redis import get_redis
from app.db.session import get_db
from app.schemas.chat import (
    BookingInfoResponse,
    ChatRequest,
    ChatResponse,
    SourceResponse,
)
from app.services.booking_workflow import process_booking_message
from app.services.chat_memory import (
    get_chat_history,
    save_chat_message,
)
from app.services.rag_service import generate_rag_answer
from app.services.retrieval import RetrievedChunk

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)

RedisDependency = Annotated[
    Redis,
    Depends(get_redis),
]

DatabaseDependency = Annotated[
    Session,
    Depends(get_db),
]


@router.post("", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    redis_client: RedisDependency,
    db: DatabaseDependency,
) -> ChatResponse:
    """Handle document-based chat and interview booking."""

    session_id = request.session_id or uuid4()
    session_key = str(session_id)

    try:
        # 1. Retrieve previous conversation history from Redis.
        history = await get_chat_history(
            redis_client,
            session_key,
        )

        # 2. Check whether the message belongs to an interview booking.
        booking_result = await process_booking_message(
            db=db,
            message=request.message,
            history=history,
        )

        booking_response = None

        if booking_result is not None:
            # 3. Handle the interview booking response.
            answer = booking_result.answer
            retrieved_chunks: list[RetrievedChunk] = []

            if booking_result.booking is not None:
                booking = booking_result.booking

                booking_response = BookingInfoResponse(
                    id=booking.id,
                    candidate_name=booking.candidate_name,
                    candidate_email=booking.candidate_email,
                    scheduled_at=booking.scheduled_at.astimezone(
                        ZoneInfo(booking.timezone)
                    ),
                    timezone=booking.timezone,
                    status=cast(
                        Literal["REQUESTED", "CONFIRMED", "CANCELLED"],
                        booking.status,
                    ),
                )

        else:
            # 4. Handle ordinary document-based questions using RAG.
            answer, retrieved_chunks = await generate_rag_answer(
                question=request.message,
                history=history,
            )

        # 5. Save the current user message in Redis.
        await save_chat_message(
            redis_client,
            session_key,
            role="user",
            content=request.message,
        )

        # 6. Save the assistant response in Redis.
        await save_chat_message(
            redis_client,
            session_key,
            role="assistant",
            content=answer,
        )

        # 7. Convert retrieved chunks into API response objects.
        sources = [
            SourceResponse(
                document_id=chunk["document_id"],
                filename=chunk["filename"],
                chunk_index=chunk["chunk_index"],
                score=chunk["score"],
            )
            for chunk in retrieved_chunks
        ]

        return ChatResponse(
            session_id=session_id,
            answer=answer,
            sources=sources,
            booking=booking_response,
        )

    except Exception as exc:
        logger.exception(
            "Chat processing failed for session %s.",
            session_key,
        )

        raise HTTPException(
            status_code=502,
            detail="Chat processing failed. Check application logs.",
        ) from exc
