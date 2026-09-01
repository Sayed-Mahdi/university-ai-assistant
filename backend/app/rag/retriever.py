import math
import re
from collections import Counter
from dataclasses import dataclass

from app.rag.chunker import TextChunk


@dataclass(frozen=True)
class SearchResult:
    chunk: TextChunk
    score: float


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


class InMemoryRetriever:
    def __init__(self) -> None:
        self._chunks: list[TextChunk] = []
        self._document_frequency: Counter[str] = Counter()

    def index(self, chunks: list[TextChunk]) -> None:
        self._chunks = chunks
        self._document_frequency.clear()

        for chunk in chunks:
            unique_terms = set(tokenize(chunk.text))
            self._document_frequency.update(unique_terms)

    def search(
        self,
        query: str,
        top_k: int = 3,
    ) -> list[SearchResult]:
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero")

        if not self._chunks:
            return []

        query_terms = tokenize(query)

        if not query_terms:
            return []

        results: list[SearchResult] = []
        total_documents = len(self._chunks)

        for chunk in self._chunks:
            chunk_terms = tokenize(chunk.text)
            term_counts = Counter(chunk_terms)
            score = 0.0

            for term in query_terms:
                term_frequency = term_counts[term]

                if term_frequency == 0:
                    continue

                document_frequency = self._document_frequency[term]

                inverse_document_frequency = math.log(
                    (total_documents + 1) / (document_frequency + 1)
                ) + 1

                normalized_frequency = term_frequency / len(chunk_terms)

                score += normalized_frequency * inverse_document_frequency

            if score > 0:
                results.append(
                    SearchResult(
                        chunk=chunk,
                        score=score,
                    )
                )

        results.sort(key=lambda result: result.score, reverse=True)

        return results[:top_k]