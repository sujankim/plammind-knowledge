from typing import Literal

from google import genai
from google.genai import types

from app.core.config import get_settings


EmbeddingTask = Literal[
    "RETRIEVAL_DOCUMENT",
    "RETRIEVAL_QUERY",
]


def create_gemini_client() -> genai.Client:
    """Create a Gemini API client."""

    settings = get_settings()

    if not settings.gemini_api_key:
        raise ValueError("GEMINI_API_KEY is not configured.")

    api_key = settings.gemini_api_key.get_secret_value()

    if not api_key or api_key.startswith("replace_with"):
        raise ValueError("A valid GEMINI_API_KEY must be configured.")

    return genai.Client(api_key=api_key)


async def generate_embeddings(
    client: genai.Client,
    texts: list[str],
    task_type: EmbeddingTask = "RETRIEVAL_DOCUMENT",
) -> list[list[float]]:
    """Generate embeddings for a list of text inputs."""

    if not texts:
        raise ValueError("At least one text input is required.")

    if any(not text.strip() for text in texts):
        raise ValueError("Text inputs cannot be empty.")

    settings = get_settings()

    response = await client.aio.models.embed_content(
        model=settings.embedding_model,
        contents=texts,
        config=types.EmbedContentConfig(
            task_type=task_type,
            output_dimensionality=settings.embedding_dimensions,
        ),
    )

    if not response.embeddings:
        raise RuntimeError("Gemini returned no embeddings.")

    if len(response.embeddings) != len(texts):
        raise RuntimeError("Gemini returned an unexpected number of embeddings.")

    embeddings: list[list[float]] = []

    for embedding in response.embeddings:
        if embedding.values is None:
            raise RuntimeError("Gemini returned an empty embedding.")

        vector = [float(value) for value in embedding.values]

        if len(vector) != settings.embedding_dimensions:
            raise RuntimeError("Unexpected embedding dimensions.")

        embeddings.append(vector)

    return embeddings