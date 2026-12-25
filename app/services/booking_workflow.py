from dataclasses import dataclass
from zoneinfo import ZoneInfo

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models.booking import InterviewBooking
from app.schemas.booking import BookingExtraction
from app.services.booking_extraction import extract_booking_details
from app.services.booking_service import create_interview_booking
from app.services.chat_memory import ChatMessage

BOOKING_SAVED_MESSAGE = (
    "Your interview request has been saved successfully."
)

MISSING_INFO_PREFIX = (
    "To complete your interview request,"
)


BOOKING_ACTIONS = (
    "book",
    "schedule",
    "arrange",
    "reschedule",
    "reserve",
    "request",
    "set up",
)

BOOKING_PHRASES = (
    "interview slot",
    "interview appointment",
    "i want an interview",
    "i'd like an interview",
    "i would like an interview",
    "my interview is on",
)


@dataclass
class BookingWorkflowResult:
    """Result returned by the interview booking workflow."""

    answer: str
    booking: InterviewBooking | None = None


def is_booking_request(message: str) -> bool:
    """Check whether a message may contain an interview booking request."""

    normalized_message = message.lower().strip()

    has_booking_action = any(
        action in normalized_message
        for action in BOOKING_ACTIONS
    )

    has_booking_phrase = any(
        phrase in normalized_message
        for phrase in BOOKING_PHRASES
    )

    mentions_interview = "interview" in normalized_message

    return (
        has_booking_phrase
        or (has_booking_action and mentions_interview)
    )


def is_pending_booking(history: list[ChatMessage]) -> bool:
    """Check whether the assistant previously requested missing details."""

    if not history:
        return False

    last_message = history[-1]

    return (
        last_message["role"] == "assistant"
        and last_message["content"].startswith(MISSING_INFO_PREFIX)
    )


def get_active_booking_history(
    history: list[ChatMessage],
) -> list[ChatMessage]:
    """Ignore previous booking conversations that are already completed."""

    for index in range(len(history) - 1, -1, -1):
        message = history[index]

        if (
            message["role"] == "assistant"
            and BOOKING_SAVED_MESSAGE in message["content"]
        ):
            return history[index + 1:]

    return history


def get_missing_fields(
    details: BookingExtraction,
) -> list[str]:
    """Find the booking information that has not been provided."""

    missing_fields = []

    if not details.candidate_name or not details.candidate_name.strip():
        missing_fields.append("your full name")

    if not details.candidate_email:
        missing_fields.append("your email address")

    if not details.interview_date:
        missing_fields.append("your preferred interview date")

    if not details.interview_time:
        missing_fields.append("your preferred interview time")

    return missing_fields


async def process_booking_message(
    db: Session,
    message: str,
    history: list[ChatMessage],
) -> BookingWorkflowResult | None:
    """
    Process an interview booking request.

    Returns None when the message is not an interview booking request.
    """

    # 1. Ignore booking conversations that have already been completed.
    active_history = get_active_booking_history(history)

    # 2. Determine whether this is a new or ongoing booking conversation.
    booking_requested = is_booking_request(message)
    booking_pending = is_pending_booking(active_history)

    if not booking_requested and not booking_pending:
        return None

    # 3. Extract booking details using Gemini.
    try:
        details = await extract_booking_details(
            message=message,
            history=active_history,
        )

    except ValidationError:
        return BookingWorkflowResult(
            answer=(
                f"{MISSING_INFO_PREFIX} a valid email address. "
                "Please check your email and provide it again."
            )
        )

    # 4. Do not handle ordinary questions as booking requests.
    if not details.booking_intent and not booking_pending:
        return None

    # 5. Find information that is still missing.
    missing_fields = get_missing_fields(details)

    if missing_fields:
        missing_information = ", ".join(missing_fields)

        return BookingWorkflowResult(
            answer=(
                f"{MISSING_INFO_PREFIX} "
                f"I still need {missing_information}. "
                "Please provide the missing information."
            )
        )

    # 6. Validate the details and save the booking.
    try:
        booking = create_interview_booking(
            db=db,
            details=details,
        )

    except ValueError as exc:
        return BookingWorkflowResult(
            answer=(
                f"{MISSING_INFO_PREFIX} "
                f"a valid future interview date and time. "
                f"{exc} Please provide an updated date and time."
            )
        )

    # 7. Return a booking request confirmation.
    local_scheduled_at = booking.scheduled_at.astimezone(
        ZoneInfo(booking.timezone)
    )

    scheduled_time = local_scheduled_at.strftime(
        "%B %d, %Y at %I:%M %p"
    )

    answer = (
        f"{BOOKING_SAVED_MESSAGE}\n\n"
        f"Candidate: {booking.candidate_name}\n"
        f"Email: {booking.candidate_email}\n"
        f"Interview: {scheduled_time} ({booking.timezone})\n"
        f"Booking ID: {booking.id}\n"
        "Status: REQUESTED (awaiting confirmation)."
    )

    return BookingWorkflowResult(
        answer=answer,
        booking=booking,
    )
