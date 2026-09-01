from pathlib import Path

from app.llm.client import InferenceClient
from app.rag.chunker import TextChunk, chunk_text
from app.rag.retriever import SearchResult


def cosine_similarity(
    first: list[float],
    second: list[float],
) -> float:
    return sum(
        left * right
        for left, right in zip(first, second)
    )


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

            self.embeddings.extend(batch_embeddings)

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
            score = cosine_similarity(
                query_embedding,
                embedding,
            )

            if score >= minimum_score:
                results.append(
                    SearchResult(
                        chunk=chunk,
                        score=score,
                    )
                )

        results.sort(
            key=lambda result: result.score,
            reverse=True,
        )

        return results[:top_k]