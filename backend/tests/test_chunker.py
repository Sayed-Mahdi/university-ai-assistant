import pytest

from app.rag.chunker import chunk_text


def test_short_document_creates_one_chunk() -> None:
    chunks = chunk_text(
        text="Admissions applications close on March 15.",
        source="admissions.md",
        chunk_size=20,
        overlap=5,
    )

    assert len(chunks) == 1
    assert chunks[0].source == "admissions.md"
    assert chunks[0].position == 0
    assert "March 15" in chunks[0].text


def test_long_document_creates_overlapping_chunks() -> None:
    text = " ".join(f"word{i}" for i in range(30))

    chunks = chunk_text(
        text=text,
        source="catalog.md",
        chunk_size=10,
        overlap=2,
    )

    assert len(chunks) == 4
    assert chunks[0].text.split()[-2:] == chunks[1].text.split()[:2]


def test_empty_document_returns_no_chunks() -> None:
    assert chunk_text("", "empty.md") == []


def test_invalid_overlap_raises_error() -> None:
    with pytest.raises(ValueError):
        chunk_text(
            text="University information",
            source="test.md",
            chunk_size=10,
            overlap=10,
        )