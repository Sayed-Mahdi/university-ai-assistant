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
    assert "word8 word9" in chunks[0].text
    assert "word8 word9" in chunks[1].text  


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

def test_removes_scraped_page_noise() -> None:
    text = """# Health & Wellness
Source: https://www.clarkson.edu/student-life/health-wellness
Retrieved: 2026-09-01T23:54:19+00:00
University: Clarkson University
Home
-
Student Life
>
Health & Wellness

Student Health and Counseling Services provides support to Clarkson students.
"""

    chunks = chunk_text(
        text=text,
        source="student-life-health-wellness.md",
        chunk_size=150,
        overlap=30,
    )

    assert len(chunks) == 1
    content = chunks[0].text

    assert "Student Health and Counseling Services" in content
    assert "Source: https://" not in content
    assert "Retrieved:" not in content
    assert "University: Clarkson University" not in content
    assert "\nHome\n" not in content
    assert "\n>\n" not in content


def test_preserves_document_title_context() -> None:
    text = """# Admissions and Financial Aid

Undergraduate students can find information about applications and financial aid.
"""

    chunks = chunk_text(
        text=text,
        source="admissions-aid.md",
        chunk_size=150,
        overlap=30,
    )

    assert len(chunks) == 1
    assert "Admissions and Financial Aid" in chunks[0].text
    assert "Undergraduate students" in chunks[0].text
