from typing import Literal


ChunkingStrategy = Literal["fixed", "recursive"]

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 150

SEPARATORS = ["\n\n", "\n", " ", ""]


def validate_chunk_settings(
    chunk_size: int,
    chunk_overlap: int,
) -> None:
    """Validate chunk size and overlap."""

    if chunk_size <= 0:
        raise ValueError("Chunk size must be greater than zero.")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "Chunk overlap must be non-negative and smaller than chunk size."
        )


def fixed_chunking(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """Split text into fixed-size overlapping chunks."""

    step = chunk_size - chunk_overlap
    chunks: list[str] = []

    for start in range(0, len(text), step):
        chunk = text[start : start + chunk_size].strip()

        if chunk:
            chunks.append(chunk)

        if start + chunk_size >= len(text):
            break

    return chunks


def _recursive_split(
    text: str,
    separators: list[str],
    max_size: int,
) -> list[str]:
    """Split text recursively using progressively smaller separators."""

    if len(text) <= max_size:
        return [text]

    if not separators:
        return [
            text[index : index + max_size]
            for index in range(0, len(text), max_size)
        ]

    separator = separators[0]

    if not separator:
        parts = [
            text[index : index + max_size]
            for index in range(0, len(text), max_size)
        ]
    elif separator in text:
        raw_parts = text.split(separator)

        parts = [
            part + separator if index < len(raw_parts) - 1 else part
            for index, part in enumerate(raw_parts)
            if part or index < len(raw_parts) - 1
        ]
    else:
        return _recursive_split(text, separators[1:], max_size)

    chunks: list[str] = []

    for part in parts:
        if len(part) > max_size:
            chunks.extend(
                _recursive_split(part, separators[1:], max_size)
            )
        else:
            chunks.append(part)

    return chunks


def recursive_chunking(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    """Split text while preserving natural text boundaries where possible."""

    max_piece_size = chunk_size - chunk_overlap

    pieces = _recursive_split(
        text,
        SEPARATORS,
        max_piece_size,
    )

    chunks: list[str] = []
    current = ""

    for piece in pieces:
        if current and len(current) + len(piece) > chunk_size:
            chunks.append(current.strip())
            current = current[-chunk_overlap:] + piece if chunk_overlap else piece
        else:
            current += piece

    if current.strip():
        chunks.append(current.strip())

    return chunks


def chunk_text(
    text: str,
    strategy: ChunkingStrategy,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    """Split text using the selected chunking strategy."""

    validate_chunk_settings(chunk_size, chunk_overlap)

    if not text or not text.strip():
        return []

    if strategy == "fixed":
        return fixed_chunking(text, chunk_size, chunk_overlap)

    if strategy == "recursive":
        return recursive_chunking(text, chunk_size, chunk_overlap)

    raise ValueError(f"Unsupported chunking strategy: {strategy}")