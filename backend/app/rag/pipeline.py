from pathlib import Path

from app.rag.chunker import TextChunk, chunk_text
from app.rag.retriever import InMemoryRetriever, SearchResult


class RAGPipeline:
    def __init__(self, data_directory: Path) -> None:
        self.data_directory = data_directory
        self.retriever = InMemoryRetriever()
        self.chunks: list[TextChunk] = []

    def ingest(self) -> int:
        self.chunks.clear()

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
                document_path.relative_to(self.data_directory)
            )

            document_chunks = chunk_text(
                text=content,
                source=relative_source,
                chunk_size=150,
                overlap=30,
            )

            self.chunks.extend(document_chunks)

        self.retriever.index(self.chunks)

        return len(self.chunks)

    def retrieve(
        self,
        question: str,
        top_k: int = 3,
    ) -> list[SearchResult]:
        if not self.chunks:
            self.ingest()

        return self.retriever.search(
            query=question,
            top_k=top_k,
        )