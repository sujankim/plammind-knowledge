import pytest

from app.chunking.splitter import chunk_text


def test_fixed_chunking():
    chunks = chunk_text(
        "abcdefghij",
        strategy="fixed",
        chunk_size=5,
        chunk_overlap=2,
    )

    assert chunks == ["abcde", "defgh", "ghij"]


def test_recursive_chunking():
    chunks = chunk_text(
        "A" * 95,
        strategy="recursive",
        chunk_size=30,
        chunk_overlap=5,
    )

    assert len(chunks) > 1
    assert all(len(chunk) <= 30 for chunk in chunks)


def test_empty_text_returns_empty_list():
    assert chunk_text("", strategy="fixed") == []


def test_invalid_overlap_raises_error():
    with pytest.raises(ValueError):
        chunk_text(
            "Some text",
            strategy="fixed",
            chunk_size=10,
            chunk_overlap=10,
        )