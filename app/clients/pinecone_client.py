from pinecone import AsyncPinecone

from app.core.config import get_settings


def create_pinecone_client() -> AsyncPinecone:
    """Create an authenticated asynchronous Pinecone client."""

    settings = get_settings()

    if not settings.pinecone_api_key:
        raise ValueError("PINECONE_API_KEY is not configured.")

    api_key = settings.pinecone_api_key.get_secret_value()

    if not api_key or api_key.startswith("replace_with"):
        raise ValueError("A valid PINECONE_API_KEY is required.")

    return AsyncPinecone(api_key=api_key)