
from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class ChatRequest(BaseModel):
    """Incoming chat request."""

    message: str = Field(min_length=1, max_length=2000)
    session_id: UUID | None = None

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        message = value.strip()

        if not message:
            raise ValueError("Message cannot be empty.")

        return message


class SourceResponse(BaseModel):
    """Retrieved document source."""

    document_id: str
    filename: str
    chunk_index: int
    score: float


class BookingInfoResponse(BaseModel):
    """Interview booking information returned to the client."""

    id: UUID
    candidate_name: str
    candidate_email: EmailStr
    scheduled_at: datetime
    timezone: str
    status: Literal["REQUESTED", "CONFIRMED", "CANCELLED"]


class ChatResponse(BaseModel):
    """Chat API response."""

    session_id: UUID
    answer: str
    sources: list[SourceResponse]
    booking: BookingInfoResponse | None = None
