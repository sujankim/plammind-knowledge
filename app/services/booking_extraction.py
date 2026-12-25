
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

from google.genai import types

from app.clients.gemini_client import create_gemini_client
from app.core.config import get_settings
from app.schemas.booking import BookingExtraction
from app.services.chat_memory import ChatMessage


logger = logging.getLogger(__name__)

DEFAULT_TIMEZONE = "Asia/Kathmandu"


BOOKING_EXTRACTION_INSTRUCTION = """
You are an interview booking information extractor.

Extract interview booking details from the candidate's current
message and previous conversation.

Rules:
1. Identify whether the candidate wants to schedule an interview.
2. Extract the candidate's full name when provided.
3. Extract a valid email address when provided.
4. Extract the interview date in YYYY-MM-DD format.
5. Extract the interview time in 24-hour HH:MM format.
6. Use previous candidate messages to recover missing details.
7. Never invent missing information.
8. Return null for information that is not available.
9. Only treat information explicitly provided by the candidate
   as booking details.
10. Do not treat assistant suggestions as candidate-provided details.
11. If the candidate corrects an earlier detail, use the latest
    candidate-provided value.
12. Resolve relative dates such as tomorrow and next Monday using
    the current date supplied in the prompt.
13. If the date is ambiguous, return null rather than guessing.
14. Convert clear time expressions such as 10 AM into 10:00.
"""


async def extract_booking_details(
    message: str,
    history: list[ChatMessage],
) -> BookingExtraction:
    """Extract interview booking details using Gemini."""

    settings = get_settings()

    current_datetime = datetime.now(
        ZoneInfo(DEFAULT_TIMEZONE)
    ).strftime("%Y-%m-%d %H:%M")

    conversation = "\n".join(
        f"{item['role']}: {item['content']}"
        for item in history[-10:]
    )

    prompt = f"""
Current date and time:
{current_datetime} ({DEFAULT_TIMEZONE})

Previous conversation:
{conversation or "No previous conversation."}

Current candidate message:
{message}

Extract the interview booking information.
Use the current message and previous candidate messages together.
Resolve relative dates using the current date and time above.
"""

    gemini = create_gemini_client()

    try:
        response = await gemini.aio.models.generate_content(
            model=settings.chat_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=BOOKING_EXTRACTION_INSTRUCTION,
                response_mime_type="application/json",
                response_schema=BookingExtraction,
                max_output_tokens=300,
            ),
        )

        if not response.text:
            raise RuntimeError(
                "Gemini returned an empty booking extraction."
            )

        return BookingExtraction.model_validate_json(
            response.text
        )

    except Exception:
        logger.exception(
            "Failed to extract interview booking details."
        )
        raise

    finally:
        await gemini.aio.aclose()
        gemini.close()
