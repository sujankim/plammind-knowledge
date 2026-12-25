
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.models.booking import InterviewBooking
from app.schemas.booking import BookingExtraction


logger = logging.getLogger(__name__)

DEFAULT_TIMEZONE = "Asia/Kathmandu"


def create_interview_booking(
    db: Session,
    details: BookingExtraction,
) -> InterviewBooking:
    """Validate booking details and save the booking in PostgreSQL."""

    # 1. Check that all required information is available.
    if not details.candidate_name:
        raise ValueError("Candidate name is required.")

    if not details.candidate_email:
        raise ValueError("Candidate email is required.")

    if not details.interview_date:
        raise ValueError("Interview date is required.")

    if not details.interview_time:
        raise ValueError("Interview time is required.")

    candidate_name = details.candidate_name.strip()

    if not candidate_name:
        raise ValueError("Candidate name cannot be empty.")

    if len(candidate_name) > 255:
        raise ValueError(
            "Candidate name cannot exceed 255 characters."
        )

    if not candidate_name:
        raise ValueError("Candidate name cannot be empty.")

    # 2. Validate and convert the date.
    try:
        interview_date = datetime.strptime(
            details.interview_date,
            "%Y-%m-%d",
        ).date()

        # Ensure the date uses the required format.
        if interview_date.isoformat() != details.interview_date:
            raise ValueError("Invalid date format.")

    except ValueError as exc:
        raise ValueError(
            "Invalid interview date. Use YYYY-MM-DD."
        ) from exc

    # 3. Validate and convert the time.
    try:
        interview_time = datetime.strptime(
            details.interview_time,
            "%H:%M",
        ).time()

        if interview_time.strftime("%H:%M") != details.interview_time:
            raise ValueError("Invalid time format.")

    except ValueError as exc:
        raise ValueError(
            "Invalid interview time. Use HH:MM."
        ) from exc

    # 4. Apply the Kathmandu timezone.
    timezone = ZoneInfo(DEFAULT_TIMEZONE)

    scheduled_at = datetime.combine(
        interview_date,
        interview_time,
        tzinfo=timezone,
    )

    # 5. Reject past interview dates and times.
    current_time = datetime.now(timezone)

    if scheduled_at <= current_time:
        raise ValueError(
            "Interview date and time must be in the future."
        )

    # 6. Create the database record.
    booking = InterviewBooking(
        candidate_name=candidate_name,
        candidate_email=str(details.candidate_email),
        scheduled_at=scheduled_at,
        timezone=DEFAULT_TIMEZONE,
        status="REQUESTED",
    )

    try:
        db.add(booking)
        db.commit()
        db.refresh(booking)

        logger.info(
            "Interview booking created: %s",
            booking.id,
        )

        return booking

    except Exception:
        db.rollback()
        logger.exception("Failed to save interview booking.")
        raise
