import pytest

from app.rag.chunker import TextChunk
from app.rag.retriever import InMemoryRetriever, tokenize


@pytest.fixture
def retriever() -> InMemoryRetriever:
    chunks = [
        TextChunk(
            chunk_id="admissions-0",
            text="Graduate admissions applications close on March 15.",
            source="admissions.md",
            position=0,
        ),
        TextChunk(
            chunk_id="tuition-0",
            text="Graduate tuition is charged per academic credit.",
            source="tuition.md",
            position=0,
        ),
        TextChunk(
            chunk_id="housing-0",
            text="First-year students can apply for university housing.",
            source="housing.md",
            position=0,
        ),
    ]

    search_engine = InMemoryRetriever()
    search_engine.index(chunks)

    return search_engine


def test_tokenizer_normalizes_text() -> None:
    assert tokenize("Graduate Admissions!") == [
        "graduate",
        "admissions",
    ]


def test_retriever_returns_relevant_admissions_chunk(
    retriever: InMemoryRetriever,
) -> None:
    results = retriever.search(
        "When is the graduate admissions deadline?"
    )

    assert results
    assert results[0].chunk.source == "admissions.md"
    assert "March 15" in results[0].chunk.text


def test_retriever_returns_relevant_tuition_chunk(
    retriever: InMemoryRetriever,
) -> None:
    results = retriever.search("How is tuition charged?")

    assert results
    assert results[0].chunk.source == "tuition.md"


def test_unknown_query_returns_empty_results(
    retriever: InMemoryRetriever,
) -> None:
    results = retriever.search("cafeteria pizza menu")

    assert results == []


def test_top_k_limits_results(
    retriever: InMemoryRetriever,
) -> None:
    results = retriever.search("graduate university", top_k=1)

    assert len(results) == 1


def test_invalid_top_k_raises_error(
    retriever: InMemoryRetriever,
) -> None:
    with pytest.raises(ValueError):
        retriever.search("admissions", top_k=0)