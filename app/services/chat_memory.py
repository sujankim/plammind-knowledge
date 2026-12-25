import json
from typing import Literal, TypedDict

from redis.asyncio import Redis


HISTORY_LIMIT = 10
SESSION_TTL_SECONDS = 3600


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


def get_history_key(session_id: str) -> str:
    """Generate a Redis key for a conversation."""

    return f"chat:{session_id}:history"


async def get_chat_history(
    redis_client: Redis,
    session_id: str,
) -> list[ChatMessage]:
    """Retrieve recent messages from Redis."""

    key = get_history_key(session_id)

    messages = await redis_client.lrange(key, 0, -1)

    history: list[ChatMessage] = []

    for message in messages:
        data = json.loads(message)

        if (
            isinstance(data, dict)
            and data.get("role") in ("user", "assistant")
            and isinstance(data.get("content"), str)
        ):
            history.append(
                {
                    "role": data["role"],
                    "content": data["content"],
                }
            )

    return history


async def save_chat_message(
    redis_client: Redis,
    session_id: str,
    role: Literal["user", "assistant"],
    content: str,
) -> None:
    """Save a conversation message in Redis."""

    if not content.strip():
        raise ValueError("Message content cannot be empty.")

    key = get_history_key(session_id)

    message = json.dumps(
        {
            "role": role,
            "content": content,
        }
    )

    await redis_client.rpush(key, message)

    # Keep only the latest 10 messages.
    await redis_client.ltrim(key, -HISTORY_LIMIT, -1)

    # Expire inactive conversations after one hour.
    await redis_client.expire(key, SESSION_TTL_SECONDS)