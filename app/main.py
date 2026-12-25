from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI
from redis.asyncio import Redis
from sqlalchemy import text

from app.api.v1.endpoints.chat import router as chat_router
from app.api.v1.endpoints.documents import router as documents_router
from app.core.config import Settings, get_settings
from app.db.redis import create_redis_client, get_redis
from app.db.session import engine

SettingsDependency = Annotated[Settings, Depends(get_settings)]
RedisDependency = Annotated[Redis, Depends(get_redis)]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage shared database connections during application lifetime."""

    redis_client = create_redis_client()

    try:
        # Store the shared Redis client on application state.
        app.state.redis = redis_client

        # Verify Redis connectivity.
        await redis_client.ping()

        # Verify PostgreSQL connectivity.
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        print("Redis connection established.")
        print("PostgreSQL connection established.")

        yield

    finally:
        # Close Redis connections.
        try:
            await redis_client.aclose()
        finally:
            # Dispose of the SQLAlchemy connection pool.
            engine.dispose()

        print("Application resources released.")


app = FastAPI(
    title=get_settings().app_name,
    description="Document-based Conversational RAG Assistant with Interview Booking.",
    version="0.1.0",
    debug=get_settings().debug,
    lifespan=lifespan,
)

# Register API routers
app.include_router(
    documents_router,
    prefix="/api/v1",
)

app.include_router(
    chat_router,
    prefix="/api/v1",
)


@app.get("/health", tags=["Health"])
async def health_check(
    app_settings: SettingsDependency,
    redis_client: RedisDependency,
) -> dict[str, str]:
    """Check API and Redis availability."""

    redis_status = await redis_client.ping()

    return {
        "status": "healthy",
        "application": app_settings.app_name,
        "redis": "connected" if redis_status else "unavailable",
        "postgresql": "connected",
    }