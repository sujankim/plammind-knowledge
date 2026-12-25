
from pydantic import BaseModel, EmailStr, Field


class BookingExtraction(BaseModel):
    """Details extracted from a candidate's interview booking conversation."""

    booking_intent: bool = Field(
        description="Whether the candidate wants to schedule an interview."
    )

    candidate_name: str | None = Field(
        default=None,
        description="Candidate's full name, or null if not provided."
    )

    candidate_email: EmailStr | None = Field(
        default=None,
        description="Candidate's email address, or null if not provided."
    )

    interview_date: str | None = Field(
        default=None,
        description="Interview date in YYYY-MM-DD format, or null if not provided."
    )

    interview_time: str | None = Field(
        default=None,
        description="Interview time in 24-hour HH:MM format, or null if not provided."
    )
