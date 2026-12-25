from typing import cast

from fastapi import Request
from redis.asyncio import Redis

from app.core.config import get_settings


def create_redis_client() -> Redis:
    """Create an asynchronous Redis client."""

    settings = get_settings()

    return Redis.from_url(
        settings.redis_url.get_secret_value(),
        decode_responses=True,
        socket_connect_timeout=5,
        socket_timeout=5,
        health_check_interval=30,
        max_connections=20,
    )


def get_redis(request: Request) -> Redis:
    """Retrieve the shared Redis client from application state."""

    return cast(Redis, request.app.state.redis)