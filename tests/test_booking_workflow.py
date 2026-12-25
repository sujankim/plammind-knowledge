from app.schemas.booking import BookingExtraction
from app.services.booking_workflow import (
    BOOKING_SAVED_MESSAGE,
    MISSING_INFO_PREFIX,
    get_active_booking_history,
    get_missing_fields,
    is_booking_request,
    is_pending_booking,
)


def test_detect_booking_request():
    assert is_booking_request("I'd like to schedule an interview.")
    assert is_booking_request("Can I get an interview slot?")


def test_normal_question_is_not_booking_request():
    assert not is_booking_request(
        "What is the interview process?"
    )


def test_detect_pending_booking():
    history = [
        {"role": "user", "content": "Book an interview."},
        {
            "role": "assistant",
            "content": f"{MISSING_INFO_PREFIX} your email address.",
        },
    ]

    assert is_pending_booking(history)


def test_completed_booking_history_is_ignored():
    history = [
        {"role": "user", "content": "Book an interview."},
        {
            "role": "assistant",
            "content": BOOKING_SAVED_MESSAGE,
        },
        {"role": "user", "content": "Hello again."},
    ]

    assert get_active_booking_history(history) == history[2:]


def test_missing_booking_fields():
    details = BookingExtraction(
        booking_intent=True,
        candidate_name="Test Candidate",
        candidate_email="test@example.com",
        interview_date="2026-12-31",
    )

    assert get_missing_fields(details) == [
        "your preferred interview time"
    ]