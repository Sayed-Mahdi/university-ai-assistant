import re
from pathlib import Path

from app.llm.client import InferenceClient
from app.rag.chunker import TextChunk, chunk_text
from app.rag.retriever import SearchResult


STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "at",
    "be",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "of",
    "on",
    "the",
    "there",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "with",
}


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:
    return sum(
        left * right
        for left, right in zip(first, second)
    )


def tokenize(text: str) -> list[str]:
    return [
        token
        for token in re.findall(
            r"[a-z0-9]+",
            text.lower(),
        )
        if token not in STOP_WORDS
        and len(token) > 1
    ]


def lexical_relevance(
    question: str,
    chunk: TextChunk,
) -> float:
    query_tokens = tokenize(question)

    if not query_tokens:
        return 0.0

    query_token_set = set(query_tokens)

    chunk_text = (
        f"{chunk.source} {chunk.text}"
    ).lower()

    chunk_token_set = set(
        tokenize(chunk_text)
    )

    token_overlap = (
        len(query_token_set & chunk_token_set)
        / len(query_token_set)
    )

    source_tokens = set(
        tokenize(chunk.source)
    )

    source_overlap = (
        len(query_token_set & source_tokens)
        / len(query_token_set)
    )

    query_phrases = [
        f"{query_tokens[index]} "
        f"{query_tokens[index + 1]}"
        for index in range(
            len(query_tokens) - 1
        )
    ]

    if query_phrases:
        matching_phrases = sum(
            phrase in chunk_text
            for phrase in query_phrases
        )

        phrase_overlap = (
            matching_phrases
            / len(query_phrases)
        )
    else:
        phrase_overlap = 0.0

    score = (
        0.55 * token_overlap
        + 0.30 * phrase_overlap
        + 0.15 * source_overlap
    )

    return min(score, 1.0)


class SemanticRAGPipeline:
    def __init__(
        self,
        data_directory: Path,
        inference_client: InferenceClient,
    ) -> None:
        self.data_directory = data_directory
        self.inference_client = inference_client
        self.chunks: list[TextChunk] = []
        self.embeddings: list[list[float]] = []

    async def ingest(self) -> int:
        self.chunks.clear()
        self.embeddings.clear()

        document_paths = list(
            self.data_directory.rglob("*.md")
        ) + list(
            self.data_directory.rglob("*.txt")
        )

        for document_path in document_paths:
            content = document_path.read_text(
                encoding="utf-8"
            )

            relative_source = str(
                document_path.relative_to(
                    self.data_directory
                )
            )

            self.chunks.extend(
                chunk_text(
                    text=content,
                    source=relative_source,
                    chunk_size=150,
                    overlap=30,
                )
            )

        batch_size = 64

        for start in range(
            0,
            len(self.chunks),
            batch_size,
        ):
            batch = self.chunks[
                start:start + batch_size
            ]

            batch_embeddings = (
                await self.inference_client.embed_texts(
                    [chunk.text for chunk in batch]
                )
            )

            self.embeddings.extend(
                batch_embeddings
            )

        return len(self.chunks)

    async def retrieve(
        self,
        question: str,
        top_k: int = 3,
        minimum_score: float = 0.20,
    ) -> list[SearchResult]:
        if not self.chunks:
            await self.ingest()

        if not self.chunks:
            return []

        query_embeddings = (
            await self.inference_client.embed_texts(
                [question]
            )
        )

        query_embedding = query_embeddings[0]
        results: list[SearchResult] = []

        for chunk, embedding in zip(
            self.chunks,
            self.embeddings,
        ):
            semantic_score = cosine_similarity(
                query_embedding,
                embedding,
            )

            keyword_score = lexical_relevance(
                question,
                chunk,
            )

            hybrid_score = (
                0.65 * semantic_score
                + 0.35 * keyword_score
            )

            if hybrid_score >= minimum_score:
                results.append(
                    SearchResult(
                        chunk=chunk,
                        score=hybrid_score,
                    )
                )

        results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        return results[:top_k]